# Email inbox

Customers, staff and partners can email feedback to the platform: `feedback@`, `ideas@`, `bugs@`
and `reviews@` your inbox domain. Each email is checked, deduplicated, its attachments are read, and
it becomes at most one feedback item with source `email_intake`. An operator turns the inbox on at
deploy time; administrators then watch it and set its caps in **Administration → Sources → Email inbox**
(`/admin/sources/inbox`).
The inbox is **off by default**: without `-c inboundEmailDomain` nothing is deployed and nothing costs
anything.

## How it works

```
any sender ─► MX ─► Amazon SES receiving (spam + virus scan)
           ─► S3 voc-inbound-email-<acct>-<region>/inbound/   (KMS, private, versioned)
           ─► its receipt notification (the envelope recipients) ─► SNS voc-email-intake
           ─► SQS voc-email-intake (+ DLQ voc-email-intake-dlq)
           ─► Lambda voc-email-intake (lambda/email_intake/)
                1. guards           (verdicts, automatic / bulk mail, system senders)
                2. parse            (stdlib email, text/plain or HTML converted to text)
                3. forward          (the forwarded original; author = the customer)
                4. dedupe + thread  (Message-ID, thread, new text only, forwards)
                5. caps             (per day, per sender)
                6. relevance gate   (replies only)
                7. attachments      (one model call reads all of them)
                8. source policy    (pii: redact by default) + queue schema
           ─► the processing queue ─► processor (categories, sentiment, dimensions, ...)
           original kept under inbound-raw/<item id>/message.eml for 90 days
```

Email items use the standard ingest contract (`IngestMessage`). An email item carries:

| Field | Value |
|---|---|
| `id` | `em_` + a hash of the `Message-ID` (a forwarded original: a hash of its text) |
| `title` | The subject |
| `text` | The new text only, then an `Attachments:` section (one line per attachment: name and summary, "not relevant" or "not read") |
| `source_channel` | The alias it was sent to (`feedback`, `ideas`, ...) |
| `dimensions.feedback_type` | From the alias or a subject tag (below); none for `feedback@` (the processor infers it) |
| `metadata` | `email` (the sender, lower-cased; redacted under `pii: redact`), `thread_id`, `message_hash`, `attachment_count`, `attachments_key` (the `inbound-raw/` prefix of the original), `is_reply`, `forwarded`, `spf_verdict` / `dkim_verdict` / `dmarc_verdict` |

### Aliases and subject tags

| Address or tag | `feedback_type` |
|---|---|
| `feedback@` | none: the processor decides |
| `ideas@`, `[idea]`, `[feature]`, `[request]` | `feature_request` |
| `bugs@`, `[bug]` | `bug` |
| `reviews@`, `[review]` | none: the processor decides (`review` is not a type) |
| `[question]` | `question` |
| `[praise]`, `[kudos]` | `praise` |

A subject tag wins over the alias. `feedback_type` is a built-in dimension on every deployment
([dimensions.md → Feedback type](dimensions.md#feedback-type-built-in)); the model infers it
when nothing else sets it, so the inbox needs no "Create dimension" step. The older
`POST /settings/email-inbox/feedback-type-dimension` route still exists and answers `created: false`. Mail to any other
local part at the domain is accepted on the channel of that local part.

## Guards

The inbox is public, so every email passes cheap, deterministic checks first. A dropped email is
counted (Administration → Sources → Email inbox → today) and deleted; **nothing is ever sent back**: no bounce, no
auto-reply, no backscatter.

| Reason | Rule |
|---|---|
| `spam`, `virus` | SES's `X-SES-Spam-Verdict` / `X-SES-Virus-Verdict` is not `PASS` (a missing verdict fails). SPF, DKIM and DMARC are recorded, never required: forwarded mail often fails SPF |
| `auto_reply` | `Auto-Submitted` other than `no`, `X-Autoreply` / `X-Autorespond` / `X-Auto-Reply`, `X-Auto-Response-Suppress: OOF`, or an out-of-office subject ("Automatic reply", "Out of office", "Abwesenheit", "Réponse automatique", ...) |
| `bulk` | `Precedence: bulk`, `list` or `junk`, or a `List-Id` header |
| `loop_sender` | mailer-daemon, postmaster, noreply-, bounce- and notification-style senders, the null sender `<>`, no sender, or a sender at the inbox domain or one of its subdomains |
| `sender_cap` | More than the per-sender cap today (default 20). The cap counts the full address when SES's SPF or DKIM verdict is `PASS`; an unauthenticated sender shares ONE bucket with every other unauthenticated sender at the same domain, so rotating `From` addresses does not multiply it |
| `no_text` / `unparseable` / `too_large` | Nothing to read; not an email (also a structure the parser cannot survive: recursion or memory exhausted, or `message/rfc822` nested more than 3 levels deep); over 25 MB (checked from the object's size before it is downloaded) |

Caps are checked before any model call and are admin-editable in Administration → Sources → Email inbox. Days are UTC.

**The overall daily cap (`daily_cap`, default 200) never drops mail.** Past it an email is
**deferred** exactly like a spent model budget (below): it stays in `inbound/` and is retried after
00:00 UTC, so a flood can delay real feedback but not lose it. Each deferral counts as `deferred`,
emits the `EmailDailyCapHit` metric and logs a warning. A flood lasting several days ends in the
intake DLQ (9 receives), with the email still in `inbound/` until its 90-day expiry.

Attachment sizes are taken from the encoded payload before anything is decoded, and only an
attachment that will be read is decoded.

## Deduplication and threads

Cheapest first:

1. **The same email twice** (several aliases, CC'd copies, an SES retry): the item id is a hash of
   the `Message-ID`, and a marker row says it was ingested. Counted as `duplicate_message`.
   A copy re-sent under a NEW `Message-ID` (a client re-send, a relay that rewrites ids; SES itself
   assigns a fresh id to every message it sends) is caught by its text instead: the same sender's
   same new text within 14 days joins its first thread and is counted as `seen_in_thread` (step 3).
2. **Threads.** `thread_id` is a hash of the root `Message-ID` (the first `References` id, else
   `In-Reply-To`). Without those headers, a `Re:` subject joins the thread with the same normalised
   subject (`Re:`, `Fwd:`, `AW:`, `RV:`, `TR:`, `[tags]` stripped) from the same sender domain within 14
   days. A fresh email (no `Re:`) always starts its own thread, so "Question" from two customers never
   merges.
3. **Only the new part counts.** Quoted history is cut (`>` lines, "On ... wrote:" in English, German,
   French, Spanish, Portuguese, Italian, Dutch, Scandinavian and Polish, Outlook `From:` / `Sent:` blocks,
   `-----Original Message-----`), and so are signatures (`-- `, "Sent from my iPhone", a sign-off such as
   "Best regards," near the end). The rest is hashed: a hash already seen in the thread bumps the
   thread's `repeats` counter instead of creating an item (`seen_in_thread`).
4. **Relevance gate**, replies only. A one-liner ("thanks", "+1", "ok") is `no_new_info` without a model
   call. Anything else gets ONE call on the `utility` surface (Flex tier where the model serves it,
   16 output tokens): `new_feedback` becomes a new item in the thread, `no_new_info` is counted and
   dropped. When the gate cannot answer, the reply is kept.
5. **Forwards.** A `Fwd:` / `FW:` / `WG:` / `TR:` email with an inline forward (Gmail's
   `---------- Forwarded message ---------`, an Outlook header block) or an attached `.eml` is read as
   the original: the customer is the author, the forwarder is not. The same original forwarded again,
   by anyone, is one item: the forward row counts `forwards` and keeps `forwarded_by` as a set of
   forwarder **domains** (never addresses), an importance signal.

Feedback items are written once. A reply with new text is a **separate item sharing the
`thread_id`**; the root item never changes.

State lives in `voc-watermarks` (no new table), rows `email_intake#thread#…`, `#subject#…`,
`#content#…`, `#message#…`, `#forward#…` and `#sender#…`, each with a `ttl` (thread 90 days, subject 14,
content 14, message 30, forward 180, sender 2). The content row is the sender's address and the email's content
hash, hashed together, naming the thread a re-sent copy joins; the sender row is the per-sender daily count,
`email_intake#sender#<hash>#<day>` (the first 32 hex characters of the address's unsalted SHA-256 when SPF or DKIM
passed, else of `domain:<sender domain>`; the UTC day), its key built by `lambda/shared/email_intake_keys.py`, the
one source the erasure reads too. A workspace's rows are the same under `WS#{ws}#email_intake#…`, each listed in
voc-aggregates' `WS#{ws}#WATERMARK_KEYS`, a sender row in the senders' own listing, `WS#{ws}#EMAIL_SENDER_KEYS`
(8.00.00: so an erasure's delete there reaches no other plugin's listing). Daily counters and caps live in `voc-aggregates`
(`EMAIL_INTAKE#stats` / day, `SETTINGS#email_intake` / `config`).

## Attachments

Read before ingest, in **one** Converse call per email on the `utility` surface:

- read (at most 5 per email): PDF, DOC, DOCX, XLS, XLSX, CSV, HTML, TXT, MD (up to 4.5 MB each) and
  PNG, JPEG, GIF, WEBP (up to 3.75 MB each);
- a nested `.eml` is parsed as an email (a forward as attachment);
- listed as "not read": larger files, other types, the sixth attachment onwards;
- skipped silently: inline logos (an image with a Content-ID under 40 KB), calendar invites,
  archives, executables and signatures (`.p7s`, `.asc`).

The model writes, per attachment, a summary of at most 400 characters for the feedback and says
whether it is relevant; an irrelevant attachment is listed by name only. The summaries go into
`text`, so the source policy redacts them with the body. Attachment content reaches the model as
document and image blocks, the subject only inside a `data_block('email', ...)` fence: an
instruction inside an email or a file is data. When the call fails, the names are listed and the
email is still ingested.

## Daily model budget

Every model call (relevance gate, attachment read) takes one from today's budget (`daily_model_calls`,
default 400). Past it, an email that needs a call is **deferred, never dropped**: it stays in `inbound/`,
its SQS message is hidden until shortly after 00:00 UTC (at most 12 hours per receive), and it is
retried then. The intake queue allows 9 receives before the DLQ, so a deferral survives several days.

**During the migration's freeze (8.00.00; [multi-workspace.md](multi-workspace.md), the migration into `default`).** While the migration's freeze row stands the intake decides no email and writes
nothing (`MigrationFrozen`, counted `EmailDeferredFrozen`): the record fails with its message hidden for 90 minutes,
and once the row goes the email is decided by the move as it then stands. A freeze of up to about 6 hours uses up to
5 of the 9 receives, which leaves a frozen email four: one to be decided, two for model-budget deferrals (about a
day) and one spare, not several days;
one of about 12 hours or more sends it to the alarmed intake DLQ, redriven once the row is gone. The
`email-intake-age` alert (with alerting on) fires when the queue's oldest message is past 36 hours
([multi-workspace.md](multi-workspace.md), the cut-over mark, step 1).
Set the budget to 0 to read no attachments and gate no replies at all (every such email waits).

## Privacy

- The source profile for `email_intake` defaults to **`pii: redact`** (a built-in default in
  `shared/source_profiles.py`): names, email addresses, phone numbers, IBANs, cards and IPs in the
  subject, text, attachment summaries and every metadata value are replaced before archive or queue,
  and the author is dropped ([source-policies.md](source-policies.md)). Saving a profile for
  `email_intake` in Administration → Privacy & access → Source policies replaces that default.
  Without a profile, the inbox takes the stricter of its built-in `redact` and the deployment's default PII policy
  for sources without a profile ([Sources without a profile](source-policies.md#sources-without-a-profile)):
  a default of `allow` (a deployment upgraded from 7.09.05 or earlier) leaves the inbox at `redact`, a default of
  `summary_only` makes it `summary_only`. The inbox settings (`GET /settings/email-inbox`, its `pii`) show the policy it applies.
- **The one exception** to "the redacted message is the only copy": the original email, attachments included, is kept under `inbound-raw/<item id>/message.eml` in the
  inbound bucket for **90 days** (lifecycle rule), KMS-encrypted, never public, reachable only by the
  intake Lambda and account administrators. `metadata.attachments_key` points to it. Dropped and
  deduplicated emails keep no copy. The copy keeps the full attachments, which the item only
  summarises, available for those 90 days. Since 8.00.00 a workspace's email keeps its own copy,
  `inbound-raw/ws/<ws>/<item id>/`, so an email to two workspaces is two copies, and an erasure reaches the copy
  (below, [Erasure of the copies](#erasure-of-the-copies)).
- <a id="raw-copies"></a>**Raw copies.** When the `email_intake` profile permits a raw copy (`pii: allow`; NOT the
  default `redact`, so by default nothing is written), the email as received goes to the raw lake:
  `raw/email_intake/{y}/{m}/{d}/<item id>/<sha16>.eml` (`message/rfc822`, connector `email_intake`), and the item's
  `s3_raw_uri` names it, so retention and erasure delete it with the item. Filtered mail of such a source (a repeat in
  its thread, a reply without new information) is kept the same way with the S3 metadata `drop-reason`; spam, viruses,
  automatic and unreadable mail, duplicates and mail over the sender cap never are (so the caps still bound storage).
  The `inbound-raw/` copy above is unchanged. The copy is written before the item is queued (the queued item names
  it); if queueing then fails, the copy stays with no item pointing at it (named, since 8.00.00, in its people's raw
  copies row, so an erasure by email reaches it: [Erasure of the copies](#erasure-of-the-copies)), and a redelivery
  of the same mail maps to the same key (its content hash), so it writes nothing new.
- Customer data under `pii: redact` keeps no sender address, so an erasure by email cannot match it
  (there is nothing to match); under `allow` the lower-cased address is kept and erasure finds it.
- <a id="erasure-of-the-state-rows"></a>**The state rows.** An erasure by email without a source (the deployment's,
  or a workspace's own) also deletes the address's sender rows: voc-retention's `email_senders` phase
  (`lambda/jobs/retention/email_senders.py`) reads the address as the intake reads a `From` header (`parseaddr`,
  trimmed, lower-cased, through `lambda/shared/email_intake_keys.py`; a value with no `@`, or naming a `domain:`
  bucket, reaches nothing) and deletes its counter rows of today and the 5 days before (the day, the 2-day `ttl` set
  at its first count, then a 3-day allowance for DynamoDB's TTL sweep) by their exact keys, with no GetItem, Query or Scan of voc-watermarks (each DeleteItem
  returns the deleted row only to count it), in the deployment's scope and every listed workspace's (the migrating
  default's copies among them; a workspace's own erasure: its own), and in a workspace the directory rows of today
  and the 8 days before (put again at every count, each one's `ttl` 2 days plus a 3-day margin after that count, then
  the same sweep allowance, so one can outlive its counter row's window), counted on the job and audit rows
  (`email_sender_rows_deleted`, the counter rows that existed). DynamoDB documents no bound on its TTL sweep
  ("typically within a few days"): a sender or directory row it has not removed past its window stays until it does. IAM pins
  these deletes to partitions only, every sender's rows and, since 8.00.00, every sender's directory rows of a
  workspace (its own listing, `WS#{ws}#EMAIL_SENDER_KEYS`, apart from the plugins' watermarks); for the rows listed
  before the upgrade (in `WS#{ws}#WATERMARK_KEYS`, until their `ttl`) every plugin's directory rows of a workspace,
  a grant the next release removes (TENETS.md
  tenet 6's gaps); the code holds them to the erased address's keys. The other state rows are reached only by their
  `ttl`: a forward is keyed on the original's content hash and keeps forwarder domains only, a subject row is the
  subject and the sender's domain, threads and messages are ids, and the `domain:<domain>` sender bucket is
  everyone's at the domain; no address leads to them without a Scan of voc-watermarks. A content row (the address
  hashed with the email's content hash) is left to its 14-day `ttl` by choice: its key could be built from an erased
  item's `metadata.message_hash`, but only for an item the erasure matches by address (`pii: allow`), never for a
  forward (the row is the forwarder's), and only while the items phase holds the item: since 8.00.00 that phase
  deletes it (below).
- <a id="erasure-of-the-copies"></a>**Erasure of the copies** (8.00.00). Two ways reach what the inbox keeps beside
  an item (`lambda/jobs/retention/email_copies.py`), each counted on the job and audit rows
  (`email_copies_deleted`, the objects, also in `deleted_objects`; `email_content_rows_deleted`):
  - *The item.* Every run that deletes an `email_intake` item (a retention window, an erasure by any field) first
    deletes every version under its original folder in the inbound bucket and, when the item keeps the sender's
    address (`pii: allow`), its content row, rebuilt from the address and `metadata.message_hash`, with its directory
    rows. A forward's content row is the forwarder's and stays. A workspace item written before 8.00.00 has its
    original at the deployment's shape, one object for every workspace the email reached: the deployment's run deletes
    it; a workspace's own job lists it in `files_needing_review` instead (it never deletes another workspace's copy).
  - *The address.* Before it queues a message the intake names its copies under each person the email names (its
    sender, a forward's original author): the day's copies row (`email_intake#copies#<address hash>#<day>`, the
    originals, its `ttl` 93 days) and, for a raw copy no item may name (filtered mail, a copy whose message was never
    queued), the month's raw copies row (`email_intake#rawcopies#<address hash>#<YYYY-MM>`, no `ttl`, as the copy). An
    erasure by email (without a source, or limited to `email_intake`) reads the address's rows of the last 97 days and
    of every month since 2026-12, one BatchGetItem per 100 keys, in the deployment's scope and every listed
    workspace's (a workspace's own job: its own), and deletes every version of each copy they name, each with a
    tombstone first (`AUDIT#tombstone#email_intake` / `original#<item id>` or `rawcopy#<item id>`, a workspace's
    `<ws>#…`: no address, no content), then the rows and their directory rows. So a redacted item's original, which
    keeps the address the item does not, is reached too. A key a row names outside its scope's own shape is listed for
    review, never deleted. An email accepted before 8.00.00 has no copies row: its original is reached through its item
    and otherwise expires within the 90 days.
  - IAM (`lib/stacks/retention-email-copies.ts`): with `-c inboundEmailDomain`, `s3:ListBucketVersions` held to
    `inbound-raw/` and `s3:DeleteObject` / `s3:DeleteObjectVersion` on `inbound-raw/*` of the inbound bucket (never
    `inbound/`, never a read); on voc-watermarks DeleteItem of the content and copies rows and BatchGetItem of the
    copies rows, pinned by `dynamodb:LeadingKeys` to those kinds (every address's rows of a kind: the code builds the
    erased address's keys only, TENETS.md tenet 6's gaps). In a workspace these rows are listed in the senders' own
    listing (`WS#{ws}#EMAIL_SENDER_KEYS`), which the hard delete sweeps.

## Costs

Pay-per-use only; nothing runs when no mail arrives:

- SES receiving: per 1,000 emails and per 256 KB of incoming mail
  ([pricing](https://aws.amazon.com/ses/pricing/)).
- S3 (≤ 90 days per email), SQS, one Lambda run per batch of up to 5 emails (at most 2 at once).
- Per accepted email: the processor's usual Comprehend, Translate and Bedrock enrichment, plus at most
  two inbox model calls (gate, attachments), bounded by the daily model budget, plus Comprehend PII
  detection for redaction.

## Deploy and configure a custom domain

### Flags

| Flag | Meaning |
|---|---|
| `-c inboundEmailDomain=voc.example.com` | Turns the inbox on: SES receives for this domain |
| `-c inboundEmailHostedZoneId=Z…` | A Route 53 public hosted zone: CDK writes the MX record and the DKIM CNAMEs into it |
| `-c inboundEmailHostedZoneName=example.com` | The zone's name, when it is not the domain's parent |
| `-c inboundEmailRuleSet=<name>` | Add the rule to this EXISTING receipt rule set (normally the region's active one) |
| `-c inboundEmailCreateIdentity=false` | Do not create the SES domain identity (it already exists) |

Example (a Route 53 zone `example.com`, an active rule set already in the region):

```bash
npm run deploy:infra -- -c inboundEmailDomain=voc.example.com \
  -c inboundEmailHostedZoneId=Z0123456789ABCDEFGHIJ \
  -c inboundEmailRuleSet=<the active rule set>
```

### Step by step

1. **Choose a region where SES receives email** (for example us-east-1, us-west-2, eu-west-1; see the
   [SES endpoints](https://docs.aws.amazon.com/general/latest/gr/ses.html)). The MX record points at
   `inbound-smtp.<region>.amazonaws.com`.
2. **Choose the domain.** A subdomain you control (`voc.example.com`) keeps the inbox apart from your
   company mail. Two things cannot be used: `on.aws` is AWS's own domain (nobody can point mail at it),
   and the WorkMail test domain (`*.awsapps.com`) is gone with WorkMail, which stopped taking new customers
   on 2026-04-30 and shuts down on 2027-03-31.
3. **DNS.**
   - Route 53 zone in this account: pass `inboundEmailHostedZoneId`. CDK creates the MX record and the
     three DKIM CNAMEs. Check that no other MX exists for the same name.
   - External DNS: deploy without it. The stack outputs `InboundEmailMxRecord` and
     `InboundEmailDkimRecord1..3`; give them to your DNS admin.
   - No domain yet: `voc-datalake/scripts/register-domain.sh <domain>` prints the Route 53 Domains
     registration command (about USD 15 a year for common TLDs). It never buys anything itself:
     registration costs money, needs contact details and sends a verification email, so you run it
     yourself, once.
4. **Verify the domain in SES.** CDK creates the SES domain identity (Easy DKIM) for the inbox domain;
   with a zone it verifies on its own within minutes. A verified parent domain already covers sending
   from a subdomain; the subdomain identity makes receiving explicit. If the identity already exists,
   pass `inboundEmailCreateIdentity=false`.
5. **The receipt rule set.** Only one rule set is active per region. VoC never activates one:
   - The region already has an active set (Amazon Connect creates one, for example
     `AmazonConnectEnabledRuleSet-DO-NOT-DELETE`): pass `inboundEmailRuleSet=<its name>`. CDK adds ONE rule,
     `voc-email-intake-<account>-<region>`, matching only the inbox domain.
     Find it with `aws ses describe-active-receipt-rule-set --region <region>`.
   - No active set: deploy without the flag. CDK creates `voc-email-intake-<account>-<region>` with the
     rule and outputs `InboundEmailActivateRuleSet`, the command to activate it. Run it only if no other
     receiving rule set is needed; Administration → Sources → Email inbox warns until it is active.
6. **Test** with a sample email (any mailbox, or SES itself when the sender is a verified identity):

   ```bash
   aws sesv2 send-email --region <region> --from-email-address you@<verified domain> \
     --destination ToAddresses=feedback@voc.example.com \
     --content 'Simple={Subject={Data="Checkout keeps failing"},Body={Text={Data="The checkout says card declined."}}}'
   aws logs tail /aws/lambda/voc-email-intake-<account>-<region> --since 5m
   ```

   Administration → Sources → Email inbox shows it under **Accepted**; the item appears in the feedback list with source
   `email_intake` a minute later.

### Removing the inbox

Deploy again without `inboundEmailDomain`: the rule, queues, worker, identity and records are removed. The
inbound bucket is removed with its objects only under `-c protectData=false`; with `protectData` on (the default) it
is kept, and its objects still expire after 90 days. An own rule set is deleted with it (deactivate it first if you
activated it).

## Code

| Part | Where |
|---|---|
| CDK | `lib/stacks/email-intake.ts` (flags: `lib/utils/inbound-email.ts`), VocIngestionStack |
| Worker | `lambda/email_intake/` (`handler.py`, `intake.py`, `guards.py`, `mime.py`, `text_cleanup.py`, `state.py`, `model_calls.py`, `compose.py`, `raw_keep.py`); tests and `.eml` fixtures in `lambda/email_intake/test/` |
| Settings API | `GET` / `PUT /settings/email-inbox`, `POST /settings/email-inbox/feedback-type-dimension` (kept for older clients, answers `created: false`) (admin; `settings_handler.py`, `shared/email_intake_settings.py`) |
| UI | `frontend/src/pages/Settings/EmailInboxCard.tsx` (Administration → Sources → Email inbox) |

## In a workspace

A workspace has its own inbox settings once the deployment's projects run on workspaces (`workspacesNative`, on for a
new deployment; [multi-workspace.md → Email intake per workspace](multi-workspace.md#email-intake-per-workspace)).
Until then the inbox routes act on the deployment's settings. Its admins see and set its own caps and today's counters on the Email inbox settings, and turn on its one address, `{slug}@<domain>` (the workspace's slug at the deployment's inbound domain). Turning it on claims the slug, so no two workspaces answer one address; a slug that is one of the deployment's aliases (`feedback`, `ideas`, `bugs`, `reviews`) or a system name (`postmaster`, `abuse`, `noreply`, and the like) cannot be one, and nothing turns on while the inbox is not deployed. Turning it off releases the address; a deleted workspace's address is never another's (its slug is never reused). The address reads as on only while its settings say on and its claim names the workspace. An email to a workspace's address is that workspace's (while its address is on): it is deduplicated, capped and counted on the workspace's own state, under its own source profile, and lands in its feedback; an email to one of the deployment's aliases is the deployment's, as before, and one to both is decided for each. An address that is off, or a workspace that is not active, receives nothing, and its mail never goes to the deployment instead. An email goes where SES delivered it, its envelope recipients (SES's receipt notification names them): a workspace address in Bcc is that workspace's, and one only visible in the To or Cc but not delivered to is not. SES's receipt notification also carries the email's headers (sender, subject, recipients) into the intake queue and its DLQ, both KMS-encrypted and kept at most 14 days.
