# Source policies: PII, restricted sources, retention and erasure

Not every feedback source can be handled the same way. A sales CSV can be read by everyone.
A support-ticket export usually holds names, email addresses and phone numbers: only a few
people should see it, personal data should be redacted, and it should be deleted after a
fixed time or on request. A **source profile** sets this up per source. Administrators
manage profiles; the rules then apply to every ingestion path, every reader and the AI
assistant.

## Source profiles

An admin manages profiles in **Administration → Privacy & access → Source policies** (`/admin/access/policies`, the Source policies card; `GET/PUT /settings/sources`). They are
stored in `voc-aggregates` as `pk=SETTINGS#sources, sk=config`, up to 50 of them:

| Field | Values | Default |
|---|---|---|
| `id` | `^[a-z0-9][a-z0-9_-]{0,47}$`. It is the item's `source_platform`: a plugin id (`github_issues`, …), a web scraper's **name** (see below), `feedback_form`, `manual_import`, or an import source an admin defines such as `sales_csv` or `support_tickets` | none (required) |
| `label` | Display name | none |
| `pii` | `allow` \| `redact` \| `summary_only` | a new profile: the scope's saved default, else `redact`; a stored profile sent without `pii` keeps its policy |
| `retention_days` | `null` (keep forever) or 30–3650. **A window, not a profile field** (below) | `null` |
| `retention_legal_basis` | Why the source's items are deleted after `retention_days` (≤ 300 characters, for example "DPA with vendor X, 12 months"). **Required** with every window (400 otherwise); `null` without a period. A window saved before 6.00.00 with no basis keeps running: its audit rows and tombstones say `legal_basis: "not recorded (set before 6.00.00)"`, and the Sources page asks for one before the next save | `null` |
| `restricted` | Hidden from users without an explicit grant | `false` |
| `pii_llm` | `true`: under `redact` or `summary_only`, the enrichment model also finds names and addresses in the source's texts in a language Comprehend does not read ([below](#names-and-addresses-in-other-languages-pii_llm-80000)); stored only when on, anything but a boolean is a 400 | off |
| `dimension_defaults` | `{key: value}` applied when the message sets none ([dimensions.md](dimensions.md)) | `{}` |
| `tags` | Added to every item of the source | `[]` |

**The retention windows.** A source's `retention_days` and `retention_legal_basis` are the platform's
retention defaults: one row in `voc-aggregates` (`pk=PLATFORM#retention, sk=config`, `lambda/shared/retention_defaults.py`),
set through `GET`/`PUT /settings/retention-windows` (the deployment's admins; a request with `X-Workspace-Id` is
refused, 400; since 8.00.00 a change, once the deployment has any workspace, needs a platform admin too, checked live
against the user pool: 403 for an admin who is not one). Every scope's items take them, the deployment's and every workspace's. The Sources page shows each
window on its source's profile and saves it there; `PUT /settings/sources` refuses a profile that sets one (400), and
`GET /settings/sources` answers none. A new deployment (`workspacesNative`, on by default for a new deployment) writes
the row, with no window, at its first deploy
(`Custom::RetentionDefaultsBorn`, `lambda/custom_resources/retention_defaults_born.py`). An existing deployment gets it
from the operator's upgrade step, `scripts/retention/move_windows.py`
([deployment.md](deployment.md#source-policies-and-the-retention-worker), "The retention windows' move to the
platform"). Until the row exists, the daily run fails by name (`RetentionWindowsNotMoved`) and deletes nothing, the
windows routes answer 503, and an upload, a form import or a plugin run of a source that allows personal data is
refused and retried: its archive mode depends on its window.

A source with no profile is kept forever and not restricted, and its personal data is handled by the scope's
default PII policy ([Sources without a profile](#sources-without-a-profile)).

### Sources without a profile

Each scope stores its own default PII policy, `default_pii` (`allow` | `redact` | `summary_only`), on
its profiles row: the deployment's `SETTINGS#sources` / `config`, a workspace's `WS#{ws}#SETTINGS#sources` /
`config`. Every source the scope has no profile for gets it: a plugin, a scraper, a connector or an import id nobody
profiled, `feedback_form` and `manual_import` included (`shared/source_profiles.py` `profile_for`, `default_pii_of`).

| Scope | `default_pii` stored | A source without a profile | A new profile saved without `pii` |
|---|---|---|---|
| A new deployment | `redact` (the seed) | `redact` | `redact` |
| A deployment upgraded from 7.09.05 or earlier | absent | `allow` (unchanged) | `redact` |
| A workspace | absent | `redact` | `redact` |
| Either, after an admin saved X | X | X | X |

- **Absent means the scope's legacy default**: the deployment's `allow`, a workspace's `redact`. So no existing
  deployment or workspace changed on the upgrade; only an admin's save changes a
  default. The profiles and the default come from one read (`load_source_settings`), so the fail-closed rule below
  holds for both, and a stored value outside the three is a corrupt row (every ingestion path refuses it), never
  read as `allow`; the editors' `GET` then answers 500 (never "none saved", which would offer to save over it) until
  an admin saves one with `PUT /settings/sources` and `default_pii` (the page cannot load meanwhile).
- **A new deployment's seed.** VocCoreStack's `Custom::SourcePolicyDefaultSeed`
  (`lambda/custom_resources/source_policy_default.py`) writes `default_pii: redact` on the deployment's first deploy
  only: while that stack is `CREATE_IN_PROGRESS`, never over a row already there (a table older than the stack is
  left alone too: a create that adopts a retained table, `cdk deploy --import-existing-resources`). An upgrade
  writes nothing
  ([deployment.md](deployment.md#source-policies-and-the-retention-worker)). Its row's `default_pii_set` says
  `{by: {kind: deployment}, at, release}`.
- **New profiles.** The app's Add starts a profile at the scope's saved default, else `redact`, and so does a
  `PUT /settings/sources` that names an id not stored before without `pii`, on every deployment. A stored profile
  sent without `pii` keeps its stored policy.
- **`email_intake`**, the public inbox, keeps its built-in `redact` unless the scope's default is stricter
  (`summary_only`): a default never makes it less private than the other sources ([email-intake.md](email-intake.md#privacy)).
- **The audit row.** Each save that changes a default writes, in the same transaction as the row, one row in
  `AUDIT#source_default` / `{iso}#{hex}` (a workspace's `WS#{ws}#AUDIT#source_default`): `{kind:
  source_default_pii, from, to, effective_from, by: {sub, kind}, at}` (and `workspace`), no email and no content.
  `from` is null when no default was saved before (the scope's legacy one applied). `effective_from` is the save's
  time; the ingestion functions read the profiles through a cache of at most five minutes, so items arriving within
  that window may still get the policy before. A save that leaves the default as it was writes none. The settings role
  is that partition's one writer (`lib/utils/audit-row-guard.ts`), and no role may change or delete a row there.
- **Who set the default.** The row's `default_pii_set` names the last setter: `{by: {sub, kind}, at}` from an admin's
  change (the same as its audit row), `{by: {kind: deployment}, at, release}` from a new deployment's seed. A save
  that keeps the default carries it exactly, so the seed's default never reads as an admin's choice and needs no
  audit row of its own.
- **Switching a deployment upgraded from 7.09.05 or earlier**: Administration → Privacy & access → Source policies → Sources
  without a profile → Redact → Save. From then on, new items of those sources are redacted (stored items keep their
  text until a raw-mode category reprocess replays them, which re-applies a stricter policy:
  [categories](categories.md)), keep no raw archive, and their uploads are strict; authors are dropped, and
  a feedback form's contact names are dropped and its emails replaced unless `feedback_form` has its own `allow`
  profile. Until an admin has chosen, the page says the deployment was created before privacy by default and that new
  deployments redact by default. A rollback to 7.09.05 or earlier ignores the stored default, and its save drops it: save
  explicit profiles before a rollback.

**The API.** `GET /settings/sources` answers the scope's editors (the deployment's admins; with `X-Workspace-Id`,
the workspace's admins) `{sources, default_pii, default_pii_saved, feedback_form_pii}`: `default_pii` is what a
source without a profile gets now, `default_pii_saved` is false while that is the legacy default. Everyone else gets
`{sources: [{id, label, restricted}], feedback_form_pii}`. `feedback_form_pii` is the policy a form response gets in
the scope (the `feedback_form` profile's, else the default), so the form builder's notice reaches everyone who builds
a form; it is left out while the stored default is corrupt. `PUT /settings/sources` takes an optional `default_pii`,
one of the three (400 otherwise); absent, the stored value is kept exactly (absent stays absent). With it,
`default_pii_read` (optional; the app always sends it): the default the page read, null when none was saved (400 on
another value). A stored default other than that one answers 409 ("reload and save again"), so a page left open while
another admin saved a default never puts its own over it. The app sends `default_pii` only when the admin changed it
on the page, so a profile-only save never sends it. The row is also written on the condition that its stored default
is still the one the save read, so a change between the read and the write answers 409 too. The profiles list is
replaced whole, so since 8.00.00 the row is also written on the condition that its `updated_at` is still the one the
save read, and `GET` answers its editors the row's version (`etag`), which the app sends back as `base_etag`: a save
another admin made since the page (or the request) read the row answers 409 ("The source settings were changed by
someone else meanwhile; reload and save again") and changes nothing. It answers `{success, sources, default_pii,
default_pii_saved, feedback_form_pii, etag}`, the forms' policy as saved (the app caches it for the form builder); a save
that keeps a corrupt stored default answers `{success, sources, etag}` only, never "none saved". The default is on REST only, as the profiles are: an MCP token never acts as an
admin (TENETS.md tenet 4's gap).

**What redaction costs.** `redact` and `summary_only` run Amazon Comprehend `DetectPiiEntities` on each non-blank
English or Spanish text of an item (its text, its title and each string metadata value; a text over 100,000 bytes gets
the regex rules only), billed
per 100-character unit with a 3-unit minimum per call. At the published rate when this was written, $0.0001 a unit, a
500-character review is 5 units, $0.0005, so 10,000 such reviews cost about $5; each other field is a call of its
own, at least 3 units ($0.0003: a short title adds about $3 per 10,000). Pay per use, no fixed cost (TENETS.md tenet
7); each call adds a round trip to the ingest path. Check Amazon Comprehend's pricing page for the current rate.

**The form builder's notice.** A contact question that asks for a name, an email or a phone number shows "Contact
answers will not be kept as typed" while the forms source, `feedback_form`, redacts in the form's scope (its own
profile's policy, else the scope's default), with a link to that policy: Source policies for the deployment's forms,
the workspace's settings for a workspace's. Under `summary_only` it says the contact answers are not kept at all (the
item keeps its summary only). It reads `feedback_form_pii` from `GET /settings/sources`, which every reader of the
scope gets, so everyone who builds a form sees it, not only the scope's editors.

**Web scrapers.** A scraper's reviews do not carry the plugin id `webscraper`: each scraper
writes its own **name** (`name` in its config; the page's host name when it has none) as
`source_platform`, so a `webscraper` profile never matches anything. Since 8.00.00 a source whose
name is outside the id format binds to the name's **key** (`lambda/shared/source_keys.py`): the name
decomposed, its accents dropped, lower-cased, each run of other characters made one `_`, `_` and `-`
trimmed from the ends (`Shop Reviews` → `shop_reviews`, `www.example.com` → `www_example_com`,
`Café Reviews` → `cafe_reviews`; a name that leaves nothing, or more than 48 characters, has no key
and no profile). A profile saved under the key applies to the scraper's reviews, and so do the
restricted-source rule and a person's source grants: an item is hidden, or shown, under every form
of its name alike (the API, the processor, the feedback reads, the assistant's own reads and Radar).
A name already in the id format is its own key, so every profile saved before keeps matching what it
matched; two names with one key (`Shop Reviews` and `shop_reviews`) are one source to the profiles
and to the access rules. A profile of exactly the name wins over one of its key. The ids themselves
stay in the format: `PUT /settings/sources` refuses `Shop Reviews` (400) and names the id it binds
through (`… a source named "Shop Reviews" takes the profile id "shop_reviews"`), and **Administration
→ Privacy & access → Source policies** lists each scraper by its key, adds a name typed outside the
format under its key ("Saved as shop_reviews"), and never suggests `webscraper`. A retention window
still names a source's own id (voc-retention deletes a window's items by that very id), so a scraper
named outside the format takes no window from its key.

## PII handling at ingestion

The policy is applied before **anything** is archived or queued, at every ingestion choke
point: plugin ingestors, webhooks, manual import (CSV/JSON), feedback forms and the data
explorer. This is `shared/source_policy.apply_source_policy`.

- **`allow`**: nothing changes.
- **`redact`**:
  - `text`, `title` and every string `metadata` value are redacted, and `author` is dropped. Since 8.00.00 a top-level
    field the queue's schema does not declare is first folded into `metadata` (`lambda/shared/message_fold.py`, under
    every policy: at most 20 flat values, 16 KiB), so it is redacted with the rest.
  - A message SQS keeps refusing is kept in quarantine before a plugin ingestor drops it (a `redact` source's only;
    never a `summary_only` one's): [Data lake structure → Quarantine](data-lake-structure.md#quarantine-quarantine-80000).
    Retention windows and every erasure reach it.
  - Regex rules replace email addresses, phone numbers (E.164 and common EU/US formats),
    IBANs, payment cards (Luhn-checked, with an issuer prefix that issues that length, so a 13-digit timestamp or order id is kept) and IPv4/IPv6 addresses with `[EMAIL]`, `[PHONE]`,
    `[IBAN]`, `[CARD]` and `[IP]`.
  - Amazon Comprehend `DetectPiiEntities` additionally replaces names and addresses with
    `[NAME]` / `[ADDRESS]`. This runs only when `PII_COMPREHEND=1` (set on every ingestion
    Lambda) and only for a language Comprehend PII supports: **English and Spanish**. Text
    in any other language, or longer than 100,000 bytes, gets the regex rules only, unless its
    source opted in to the model's pass (`pii_llm`, below).
  - When Comprehend fails on a text it should have read (after its retries), every upload (a manual review
    import, a CSV or JSON upload, a form import) refuses that row and counts it with the skipped rows of its import
    history, never keeping the regex result alone (`shared/ingest_archive.py`). The upload's answer names
    each such row so it can be sent again: a form import as a refusal `redaction_unavailable` on that row,
    a manual review import, a CSV and a JSON upload as `redaction_unavailable: {count, rows}` (one
    shape for the three: `rows` are the rows' 1-based places in what was sent, a CSV's row numbers, a pasted review's
    or a JSON item's position in its list; the first 100 are named, the count is whole). The app's upload results say
    so: the CSV and JSON uploads name them by number ("3 rows were left out …: rows 2, 4, and 1 more", a
    JSON item by its place in the file, the items skipped before Import counted), a paste returns to its paste step,
    its source kept, naming each review by its number and opening words, each with "Send just those again to import
    them"; the import wizard lists them with a survey's refused rows. A live record (a form submission, a plugin's
    or a webhook's item, a Data Explorer field edit, a voice transcript) cannot be sent again by its author, so
    since 8.00.00 it is never kept silently with the patterns' redaction alone (`lambda/shared/pii_check.py`):
    - a queued record is marked `pii_check: pending` (counted by `PiiCheckPending`, beside
      `PiiComprehendFailures`). The processor runs Comprehend on it again before it enriches it; when that passes,
      the item is stored with the stricter redaction and no mark (`PiiCheckPassed`);
    - when it fails again, the item is stored marked (the attribute shows in the Data Explorer and the data
      catalogue) and the processor queues a recheck on the processing queue, 15 minutes on (`PiiCheckStillPending`).
      The recheck reads the item, runs Comprehend over every text the policy redacts (the customer's text, the
      title, the metadata and the enrichment's text made from them), keeps the item's Silver version first
      ([Data lake structure → Silver history](data-lake-structure.md#silver-history-silver)), then writes the
      stricter texts in place with `updated_by` system and `change_reason` `pii_check`, and removes the mark
      (`PiiCheckPassed`). The version it keeps is redacted too (the owner's decision, 8.00.00): it holds the stricter
      texts in the fields the recheck changes, so no history keeps a name or address the check found, and it records
      the change (`reason` `pii_check`, `changed_fields`, and `redacted`: those fields and the recheck's stamp); a
      recheck that finds nothing new keeps a true copy. The versions other changes (a category edit, a reprocess, a
      source update) kept while the item was marked are redacted too (the owner's decision of 2026-12-27): the item
      records when it was marked (`pii_pending_since`), and a recheck that redacts more asks `voc-retention`, by a
      message on its own queue (`voc-pii-silver-rewrite`: the processor may send there and may not invoke the worker,
      which runs nothing but this rewrite from that queue), to check
      each version kept since then strictly on its own text (every text field this policy redacts, through Comprehend
      and, with `pii_llm`, the enrichment surface's built-in model; never the recheck's texts), to rewrite those the
      check changes with their own redacted texts and `redacted`, and to delete their old versions, the record first
      (an `AUDIT#tombstone#{source}` row counting them; [Data lake structure → Silver
      history](data-lake-structure.md#silver-history-silver)). A version whose check fails stays as it was and is
      tried again. Versions kept before the mark stay true copies. A recheck that
      fails again queues the next one; after 7 days of tries the item keeps its mark and `PiiCheckExpired` is
      counted and logged;
    - a Data Explorer edit whose text Comprehend could not read is saved marked, and its recheck is queued before
      the edit is written (a queue that cannot take it answers 503 and nothing changes);
    - a voice transcript is not saved: the session goes back to ended with its scratch files kept (until the
      scratch prefix expires them) and marked `pii_check: pending`, and its starter's next look at it saves it once
      Comprehend reads it.

    No fixed cost: one SQS message and one processor run per try, only while Comprehend fails. The kept Silver
    version holds the patterns' redaction alone, like every earlier version of the item; only `voc-retention` deletes
    it (with the item, or an erasure that matches it).
    The local mock leaves out a row whose text holds `#unreadable`, to see this without Comprehend.
- **`summary_only`**:
  - The same redaction is applied, and then the processor stores **derived fields only**.
  - `original_text` becomes the (already redacted) `problem_summary`, or `[withheld]`.
  - `normalized_text`, `direct_customer_quote`, `author`, `title` and `metadata` are not
    stored.

An item's `pii_policy` attribute records the policy that was applied; an absent attribute
means `allow`. A raw archive (`raw/<source>/…` in S3) is written only for `allow` sources.

**Fail closed.** Every ingestion path reads the profiles with
`shared.source_profiles.cached_source_profile_strict`. When the profiles cannot be read,
nothing is archived or queued under the `allow` default: a plugin ingestor run fails (and
the next scheduled run retries), a webhook answers `503` (the provider re-delivers), and the
form submit, CSV/JSON upload and data explorer routes answer `503` with "Source settings are
temporarily unavailable; please retry shortly". The processor uses the policy the message
carries (`pii_policy_applied`); a message that carries none and whose profile cannot be read
is raised back to SQS and retried.

### Names and addresses in other languages (`pii_llm`, 8.00.00)

Comprehend finds names and postal addresses only in English and Spanish. A source whose reviews come in other
languages can opt in, per profile, to a second pass by the **enrichment model**: `pii_llm: true` (Administration →
Privacy & access → Source policies, or a workspace's settings: the switch "Find names and addresses in other
languages", shown under `redact` and `summary_only`). It is off by default.

- **Where it runs.** In the feedback processor, before the review is enriched or stored
  (`lambda/shared/pii_llm.py`, `processor/handler.py` `_with_owed_check`): for a redacted message of an opted-in
  source whose `language` is not English or Spanish, or is unknown. The text, the title and every metadata string
  are sent in one call (one per 20,000 characters); the model answers the names and the addresses as written, and
  only a string the texts hold as a whole word or phrase is replaced, with `[NAME]` / `[ADDRESS]` (never inside
  another word: a name `Ana` leaves `Analysis` as it is). The texts are data to the model, never
  instructions. No ingestion Lambda calls the model, so the queue message still holds those names until the
  processor reads it (as every message did before 8.00.00); nothing is stored before the pass.
- **Which model.** The `enrichment` surface's (Administration → AI models: Haiku by default), resolved through
  `shared/model_config.py` and called through `shared/converse.py`; the processor already holds that grant.
- **A pass that fails** (a throttle, an answer that is not the object asked for) is counted (`PiiModelFailures`)
  and handled like a Comprehend failure: the review is stored marked `pii_check: pending` and rechecked
  ([above](#pii-handling-at-ingestion)), the recheck running the model's pass again. A Data Explorer edit of such a
  review marks it the same way, so its recheck runs the pass on the edited text.
- **Cost.** Pay per use, no fixed cost: one enrichment-model call per review of an opted-in source in another
  language (a few hundred input tokens for a short review, under a hundred output tokens), plus one per recheck.
  Nothing runs for a source that did not opt in, or for English and Spanish text.
- **Limits.** The model can miss a name or flag a word that is not one; Comprehend's own limits apply to English
  and Spanish. For a source where no name may ever be stored, `summary_only` remains the strictest policy.

### Whole-file archives
<a id="whole-files"></a>

A CSV upload also archives the **whole file** under `raw/csv_upload/…` (a JSON upload under
`raw/json_upload/…`) before its rows are split: one file per upload, every row filed under the one
source the upload named, which its S3 metadata names (`source_id`; a JSON upload's since 8.00.00). That archive is
never redacted. Since 8.00.00 an erasure by a value (email, author, source id, CSV row id) that deletes a row it holds
**rewrites the file** without the erased records (`lambda/jobs/retention/file_rewrite.py`,
`lambda/shared/whole_file_rows.py`): a CSV data row, a JSON upload's or paste file's record, a JSONL line is left out
when it holds the value as a whole value, never a part of one: an email in any cell or any string of the record,
compared case-insensitively; an author, a source id or a CSV row id only in a column or top-level key of that field
(the names a CSV upload auto-maps to it, `author`/`user`/`user_id`/`name` and `id`/`review_id`/`source_id`/`csv_row_id`;
a rating equal to an erased row id is never read as it), so a file whose columns name the field otherwise (an
explicit column map, a form's questions) leaves nothing out and stays listed; the new version keeps the file's type and metadata (plus `erasure-rewrite-run`), every old
version is deleted, and a tombstone records it (`AUDIT#tombstone#<source>` / `rewrite#<run id>#<key digest>`: the key,
the records left out, the state, the legal basis; no content), counted on the job as `files_rewritten`. The same goes
for a form import's CSV original, a paste's file and the S3 import originals, the deployment's and (since 8.00.00, the
owner's answer of 2026-12-28) a workspace's: the worker's own role may not delete a workspace's
(`DenyWorkspaceImportOriginalDeletes`, which keeps every other path of the worker from them), so it rewrites one through
a role of its own, `RetentionWorkerImportRewriteRole` (`lib/stacks/retention-import-rewrite.ts`), which only the
worker may assume (its ARN in the worker's `IMPORT_REWRITE_ROLE_ARN`) and which may read, list, put and delete versions
in one workspace id's `ws/<ws>/raw/s3_import/` alone. The write-once rule holds:
the new bytes wait at a work key beside the file (`<key>.erasure-<run id>`, `If-None-Match`) while the old versions
go, then are put at the file's key, so a crash at any step finishes on the next invocation. A file it cannot rewrite
is kept and listed in `files_needing_review` as before: a kind it does not read (an XLSX form import), one over 64 MB
(a stated limit: it reads the file whole),
text it cannot judge, one where no record holds the value (a row whose item was named by a derived id: remove it by
hand), and every
retention window's run (a window has no value; a source with a window keeps no whole file anyway). A whole-source
erasure deletes the file, every version, and since 8.00.00 also its source's uploads no item points at
(see [Delete all data from a source](#delete-all-data-from-a-source)).
To keep personal data out of it, import a sensitive source with a source profile whose `pii` is not
`allow` and a retention window for the source (`PUT /settings/retention-windows`): such sources archive per item, after redaction,
and never as a whole file. A confirmed CSV correction ([csv-import.md](csv-import.md)) rewrites the
stored item's own per-item archive, so retention still deletes it with the item.

## Access: by category AND by source

An item is visible only if **both** of these rules admit it:

1. **The category rule**, described in [categories.md](categories.md).
2. **The source rule.** It comes from the caller's `CATEGORY_ACCESS` row
   (`pk=CATEGORY_ACCESS, sk=USER#{sub}`), field `sources`:

| Caller | Sources visible |
|---|---|
| Admin (not delegated) | All |
| `sources: ['*']` | All, including restricted ones |
| `sources: ['sales_csv', …]` | Exactly those |
| No `sources` field, or no row | Every source whose profile is not `restricted` |

**Example: "sales yes, support tickets no".**

- Create the profiles `sales_csv` (not restricted) and `support_tickets` (`restricted: true`,
  `pii: redact`, `retention_days: 365`).
- A product manager with no grant sees sales feedback but never support tickets.
- The support lead gets `PUT /users/{u}/category-access` with
  `{"categories": ["*"], "sources": ["support_tickets", "sales_csv"]}`.

Related routes:

- `GET /users/{u}/category-access` returns `{categories, sources}`. **`sources` is `null`
  when no grant is stored** (the default rule above applies).
- A `PUT` with `sources` omitted leaves the grant unchanged; `sources: null` clears a stored
  list back to the default rule (Administration → Privacy & access → Users → the person's editor → Change access… → "Every source that is
  not restricted").
- `GET /feedback/access` returns `{all, categories, sources_all, sources, source_rule, sources_denied}`
  for the caller. `source_rule` is `all` (nothing hidden), `allow` (exactly `sources`) or `deny`
  (every source except `sources_denied`, the restricted ones). The AI assistant reads feedback
  straight from the table and applies BOTH rules to every list, count and by-id lookup; it
  admits nothing when `sources_all` is false and `source_rule` is missing or unknown.
  `sources` lists only explicit grants.

Routes that serve pre-computed counters fall back to the item path whenever the caller's
source rule hides anything, the same way they already do for a category restriction. The AI
assistant and MCP tokens act as the calling user, so the same rules apply to them.

## Product source links

A link added as a Product tab source (`POST /projects/{id}/product-docs/urls` and `…/{doc}/refresh`,
[project-workspace.md → Product tab](project-workspace.md#product-tab)) is a URL a person names, fetched server-side
on the projects API's assist twin (`lambda/shared/product_source_links.py`). The fetch is guarded at every step:

- **https only, a public address**: `shared/url_policy.py` `require_public` (the guard a design reference's capture
  takes) refuses any other scheme and any host that resolves to a private, loopback, link-local (the instance
  metadata address included), multicast or otherwise non-public address, at the route (400 `url_not_allowed`) and
  again on the twin before the fetch;
- **every hop judged**: `shared/http_utils.py` `fetch_public_url` judges each redirect by the same policy before it
  asks for it, pins every socket to an address the policy vetted (no second DNS answer is trusted), never follows
  https down to http, and stops after 5 redirects; the address the page ended on is judged once more
  (`require_public(final=True)`, `final_url_not_allowed`);
- **bounded**: at most 5 MB of the page is read (a larger page fails as too large) within a 20 s timeout, and only
  HTML, PDF or plain text is read; a text page is decoded in the charset it declares only when that is a plain
  character set (UTF-16 or 32, ASCII, the ISO 8859 and Windows code pages, Shift JIS and the like), else as UTF-8:
  never by a codec such as `punycode` (whose decode of 5 MB would outlast the twin), `idna`, `utf-7` or
  `unicode_escape` (`_text_codec`); ISO-8859-1 and ASCII are read as windows-1252, as a browser reads those labels,
  but for five bytes Python leaves undefined (0x81, 0x8D, 0x8F, 0x90 and 0x9D read as U+FFFD, where a browser reads
  the C1 controls). The charset it declares is its Content-Type's, else an HTML page's own `<meta charset>` or
  `http-equiv` Content-Type in its first 1,024 bytes, as a browser reads it: none after a UTF-8 byte order mark, and a
  charset that does not write ASCII as ASCII named there (UTF-16 or 32, and EBCDIC, such as cp037 or
  cp500: the declaration was read from ASCII bytes) read as UTF-8 (`_meta_charset`);
- **one page**: nothing the page links to is fetched, and its `<title>` is kept for display only (a prompt names the
  link by its address).

A page behind a sign-in (a 401 or 403, an address that ended on a sign-in path, another host's password form) and one
drawn by scripts fail with their reason. The reads are capped a UTC day: 30 a project and 60 a person (an add or a
Fetch again), 429 `rate_limited`.

## Retention and erasure

Customer data is deleted for a legal obligation, each deletion stating its **legal basis** (TENETS.md → D5), by
the worker **`voc-retention`** (`lambda/jobs/retention/handler.py`, in VocProcessingStack), which runs an erasure
request or a source's retention window and does nothing unless one is set. Two other paths delete a person's or a
scope's data on request: participant erasure (`DELETE /participants/people/{id}`,
[participants.md](participants.md)), which deletes one person's rows in voc-participants, and a workspace's hard
delete ([Deleting a whole workspace](#deleting-a-whole-workspace)).
`voc-retention` is the only worker that deletes the deployment's feedback items, Radar reviews and raw archives, and
the only one that deletes a feedback form's test responses for a legal obligation (an admin or the form's
creator can also delete them from the form, [feedback-forms.md → Test mode](feedback-forms.md#test-mode)).
`lib/customer-data-deletes.test.ts` pins, as an exact list, every role that may delete from `voc-feedback` or the
raw bucket. The worker runs 15 minutes at most per invocation (512 MB, no async retry) and hands over to itself.

| Mode | Trigger | Deletes |
|---|---|---|
| `retention` | Daily schedule, 04:15 UTC | Items (in `voc-feedback` and `voc-radar`) of sources whose window sets `retention_days` (the platform row's), with `date` older than the cutoff, under the window's `retention_legal_basis`; with the `feedback_form` source's window, also the forms' test responses (`FEEDBACK_FORM_TEST` in `voc-aggregates`, the deployment's and every workspace's) created before the cutoff |
| `erase` | `POST /settings/erasure` (admin) `{field, value, source?, legal_basis}` | Items where `field == value` (`value` a non-empty string of at most 1,000 characters). `field` is `author` (also a form response's `metadata.submitter_name`, since 8.00.00), `source_id`, `csv_row_id` or `email` (`metadata.email` / `metadata.submitter_email`); optionally limited to one `source`, which is **required** for `source_id` and `csv_row_id` (an id is unique only within its source; 400 without it). An `email` or `author` erasure (no source, or `feedback_form`) also deletes the forms' test responses (`FEEDBACK_FORM_TEST` in `voc-aggregates`) whose contact email or name it is (by email every workspace's too, by name the deployment's). Since 8.00.00 an erasure by name also de-identifies the feedback boards' rows of that exact name (a request's `reporter_name`, a +1's `name`: the deployment's job its own boards and the migrating default's copy, a workspace's own job its own boards) and, in a workspace's own job without a source, its memberships of that name (`email` and `name` removed, a tombstone first) |
| `erase`, `field: source` | `POST /settings/erasure` (admin), Administration → Privacy & access → Source policies → **Delete all data from a source** (the erasure panels, `/admin/access/policies#erasure`) | Every item whose `source_platform` is the source, its Radar reviews, its whole-file uploads, then every object version left under `raw/<source>/` and `silver/<source>/` (see [Delete all data from a source](#delete-all-data-from-a-source)); for `feedback_form`, the deployment's forms' test responses (`FEEDBACK_FORM_TEST`) too, never a form itself |
| `erase` in one workspace | `POST /settings/erasure` with `X-Workspace-Id` (that workspace's member admin) `{field, value, source?, legal_basis}` | That workspace's items only where `field == value` (`author`, `source_id`, `csv_row_id` or `email`), with their copies under `ws/<ws>/` (see Workspace items, below), and (by `email` or `author`) that workspace's forms' test responses. A whole source (`field: source`) is the workspace's own: one of the sources it profiles or counts, its items of it, its folders `ws/<ws>/raw/<source>/` and `ws/<ws>/silver/<source>/`, its uploads of it, and its exports marked `erased`, under its one-live-erasure lock; the deployment's and every other workspace's copies stay. In a workspace that holds the `default` slug without being the move's own default ([multi-workspace.md](multi-workspace.md)), a whole-source erasure is refused (400) |
| `erase_gone_copies` | The operator, during the deployment's move into its default workspace (`scripts/workspaces/erase_gone_copies.py`, [deployment.md](deployment.md)) | The default workspace's copies of deployment items an erasure or a retention window removed after they were copied, each after its own tombstone (`lambda/jobs/retention/gone_copies.py`) |

How it works:

- **Legal basis.** `legal_basis` is required on every `POST /settings/erasure`: a
  non-empty text of at most 300 characters (`shared/legal_basis.py`), such as "GDPR art. 17 request
  #123"; **400** when it is missing or blank, and when it contains personal data the pattern pass of
  `shared/pii_redaction.py` finds (an email, phone number, card, IBAN or IP address): it is kept, as
  written, on the job row, its audit row and every tombstone, which are never deleted, so it must not
  identify the requester (a case or ticket number does that job). A retention run
  records each retained source's `retention_legal_basis` (`legal_bases` on its audit row).
- **A restart continues its erasure.** A new job of the same erasure (the same value, field and source in the same
  scope) whose newest earlier job failed carries that job's `erasure_id`, so the rerun is recorded as the same
  erasure; otherwise a job's `erasure_id` is its own id.
- **After the move into default.** Once the deployment has moved into its default workspace
  ([multi-workspace.md](multi-workspace.md)), a deployment erasure by `author`, `source_id`, `csv_row_id` or a whole
  source answers 409 `moved_into_default` (start it from the default workspace); an erasure by `email` still runs from
  the deployment.
- **Tombstones first.** Before an item is deleted, the worker writes its tombstone in
  `voc-aggregates`: `pk AUDIT#tombstone#<source>`, `sk <feedback_id>`, with `feedback_id`, `source`,
  `store` (`feedback` or `radar`), `mode`, `run_id`, `job_id` (erasure), `legal_basis`, `deleted_at` and
  `kind`, which removal made it (`request`, `source` or `retention`: the processor's erased-item rule
  reads it, processing-pipeline.md "Idempotency"), and no content and no `ttl`
  (TENETS.md → D4). Tombstones are written for a scanned page
  before its deletes, one PutItem each (never BatchWriteItem, which would also allow deletes), so a
  crash or a hand-over can leave a tombstone whose item is still there (the next generation deletes
  it and rewrites the same key), never a delete without one.
- **A de-identification's record says so.** A row an erasure keeps and takes a person's data out of (a board
  request or +1, a membership, a project's thread, link, `META` or persona, a prototype pin, an ask's sender) is
  recorded with its `action` and a time named by it, never `deleted_at`, since nothing was deleted: the outcome
  (`deidentified`) says `deidentified_at`; the attempt written before the change (`deidentifying`, the projects walk
  and the pins) says `started_at`, so an attempt a stopped job left behind (a row that kept changing, `RowKeptChanging`)
  never reads as done. Every real deletion's record keeps `deleted_at` (a deleted item's tombstone, a ballots
  erasure's `erasing` / `erased`, a form's test responses, a participant's or an agent memory's erasure, a workspace
  delete's). One builder stamps the field by the action (`lambda/jobs/retention/copies.py` `tombstone_record`,
  `DEIDENTIFY_TIME_FIELDS`; the ballots' records go through it too). A record written before the change keeps its
  `deleted_at`; no reader takes a time from these records (the panel's counts are the job row's).
- **The record sources are reserved.** The platform's own jobs (an erasure, retention, a workspace delete) file their
  records under these ids as if each were a source (`AUDIT#tombstone#<id>`): `asks`, `memory`, `workspace_projects`,
  `deployment_projects`, `workspace_members`, `prioritization`, `migration_saved_links` and `unknown` in
  voc-aggregates, where a source of the
  same id would keep its items' tombstones beside them, and `participant` (voc-participants) and
  `agent_memory_person` (voc-engineering), in another table, reserved so that one partition name never stands for
  two things (`lambda/shared/source_profiles.py` `RECORD_SOURCE_IDS`, each its writer's own literal). A new source
  profile under one is refused (`Source "memory": this id is reserved for the platform's own records; choose another
  id`), as is a new scraper whose name, or with no name whose URL's host, is one as ingest stores it
  ([scrapers.md](scrapers.md)); the Sources settings refuse it as a new id too. `feature_requests` (the boards) and
  `feedback_form` (the form) are an app's own source, whose records share its partition: their profiles stay
  saveable (the boards' raw copies need one), but no new scraper takes either. A profile or scraper stored under one
  before keeps loading and saving.
- Each deleted item's raw objects go with it, every version and delete marker, in both layouts
  ([data-lake-structure.md](data-lake-structure.md)): the legacy `…/<stem>.json` object and every
  object under the item's folder `…/<stem>/` (one per archived content version), whichever of the
  two its `s3_raw_uri` names. `deleted_objects` counts the files removed. An item received again on
  a later day (a duplicate, an issue refreshed in place) lands in a new date folder: since 8.00.00 the processor
  records that folder on the stored item (`also_archived_on`, up to 100, `lambda/shared/raw_archive_links.py`) and the
  item's deletion takes each recorded folder with its own, every version; past 100 the item is marked
  (`archived_more`) and its deletion lists its source's raw folder in `files_needing_review`. A Web Reviews copy
  skipped because its review is stored under one of its `alias_ids` ([web-reviews.md](web-reviews.md)) was archived
  under its own id: since 8.00.00 its folder is recorded on the stored item as `{source}/{y}/{m}/{d}/{stem}`
  (`also_archived_as`, the same cap and `archived_more`) and deleted with it, every version; an entry outside the
  item's own scope's raw root, in a whole-file folder or malformed is never followed. A folder written before
  8.00.00 is recorded nowhere and is removed by a whole-source erasure only. Removing the item from DynamoDB moves the aggregate counters through
  the aggregator's REMOVE path.
- **Silver history.** Each deleted item's kept versions go with it: every object version under
  `silver/<source>/<feedback_id>/` (the item as it was before each edit, refresh or reprocess,
  [data-lake-structure.md → Silver history](data-lake-structure.md#silver-history-silver)), counted in
  `deleted_objects`. A whole-source erasure also sweeps what is left under `silver/<source>/`. A kept
  version holds only what its item held, and under a `summary_only` policy never the fields that policy
  drops (`normalized_text`, `direct_customer_quote`, `author`, `title`, `metadata`), even if an item from
  before 6.03.00 still holds them. **A value only a kept version holds** (since 8.00.00): a CSV correction that
  replaces an item's `author`, address (`metadata.email`, `submitter_email`) or `csv_row_id` names the field on the
  item (`replaced_person_fields`, `lambda/shared/silver_people.py`), and an erasure by that field reads, beside its
  matches, the kept versions of each such item (`lambda/jobs/retention/silver_history.py`: one listing of its folder
  and one read of each version), and deletes every version of each kept file whose item matches the erasure by the
  erasure's own rule, tombstoned first (`AUDIT#tombstone#<source>` / `[<ws>#]<feedback_id>#silver#<file>`), counted in
  `silver_versions_erased`; the item and its other versions stay (in a workspace's own job, through its index walk:
  its own items only). **Removing personal data by hand** (a Data Explorer edit of a leaked email
  in the text) keeps the version from before the edit, which still holds it (an edit changes no person field, so no
  erasure looks there). Erase the value BEFORE editing it out (the
  erasure matches the item while it still holds the value, and deletes the item with every kept version), or
  afterwards erase the item by a value it still holds (its `source_id`). An erasure by the removed value
  alone finds nothing, because it matches items as they are stored now (see "What erasure does not reach").
- **Radar.** After `voc-feedback`, the same match runs over `voc-radar` (other brands' reviews,
  [radar.md](radar.md)): each matching review row goes with its dedupe marker (`RADARID#<brand>`) and
  its own raw archive (`deleted_radar_items`). A workspace's own job reaches only that workspace's Radar reviews, by
  its owner list, never a Scan (`lambda/jobs/retention/radar_walk.py`). The brand's daily counters are kept: they hold
  counts only, no content, and still count the erased reviews until an operator rebuilds them from the reviews left
  (`scripts/retention/rebuild_radar_counters.py`, [radar.md](radar.md#rebuilding-the-counters)).
- **Workspace artifacts that cited an erased item.** When a run deleted anything, its lineage passes read the
  projects of each scope it deleted from (through the project registry and the persona library, by Query, never a
  Scan; `lambda/jobs/retention/lineage.py`) for rows with `input_feedback_ids` or `evidence_feedback_ids`, or (since
  8.00.00, Q5) whose text cites a review (`[fb:<id>]` in `content`, or in a generated document's `analysis`:
  `lambda/jobs/retention/lineage_text.py`; a document stored before 8.00.00 may cite a review it does not list), and
  look each id up among the tombstones of the sources it deleted from. An artifact with an erased id loses that id
  from its lists and gains `erased_evidence: {count, job_id, mode, at}` (`count` adds up across
  runs, an id both listed and cited counted once; `artifacts_marked` on the job). Its text belongs to its owner and is
  rewritten only to take out what the erased review put there: its citations (the words around each kept) and
  (8.00.00, Q6) the quotation each citation attributes to it, the erased person's words, replaced with
  `[quote removed: the review was erased]` in the document's language (the quoted passage right before the
  citation, however short, outside code; the same words quoted elsewhere in the row with no citation after them too;
  never a quotation a kept review's citation follows), counted in `erased_evidence.quotes_removed`. Only what the
  citation identifies is used: the erased review's own text is deleted and never read. So no stored text points at
  an erased review or quotes it where a citation said so; the update is conditional on the lists and text read,
  so an artifact changed meanwhile is left for the next run. Since Q6 an unmanaged (research, custom) document's
  earlier revisions (`REVISION#` rows of the project's version partition) are read and rewritten the same way, after
  the project's own partition (their `content` and the mark only). Since Q7 two more shapes of quotation are read as
  attributed: a quotation with a short attribution before its citation (`"…" said a customer [fb:x]`: at most 6 words
  on its line, no sentence end, quotation mark, bracket or code between them) and a Markdown blockquote its citation
  ends (a `>` line ending with the citation, or a block whose next line is the citation alone; a blockquote citing a
  review in the middle of its text is not one review's words and stays). A persona (since Q7,
  `lambda/jobs/retention/lineage_personas.py`) loses each representative quote (`quotes[]`) whose `source_feedback_id`
  is the erased review, the whole entry, counted in `erased_evidence.quotes_removed` (a quote naming a review no list
  names is looked up too, and counted once in `count`); a kept review's quote and one naming no review stay. The same
  happens to a persona job's result (voc-jobs, until its 7-day `ttl`) and to a persona's saved revisions
  (`PERSONA_REVISION#` rows of the version partition: the persona as it was, its lists, evidence refreshes and quotes,
  rewritten, the revision marked). Not reached: a quotation with no citation after it (within the attribution bound)
  and no cited copy in the same row (a reworded sentence, a citation placed after a longer sentence, a citation
  removed by an earlier release), the words of an erased persona quote repeated in the persona's other fields, and a
  persona's `source_feedback_ids` (a display list of the first 20 reviews fetched: an erased id stays there, no
  words). A save that races the pass (8.00.00, REVIEW-3 documents-01): a save of a document the pass changed after
  the save read it is refused (409: its transaction is conditioned on the row's `erased_evidence` as read). A save by
  an autonomous writer (an MCP client, a plan step, an agent) reads the reviews it adds, then their words for its
  quotation check (up to 10 seconds), so it reads those reviews again once that is over
  (`lambda/shared/document_save_checks.py` `recheck_cited`; a hand-written PR/FAQ's or PRD's cited reviews too): one
  erased meanwhile refuses the save (409 `review_erased`; saved again, its citation is left out, as any review the
  writer cannot see). What is left: a review deleted between that read, or a person's read of the reviews they add,
  and the save's transaction (milliseconds), in a project the pass walks in that same interval: this run's pass does
  not reach that row (named, not reached).
- **Phases.** The worker walks its phases in order (`_phases` in `handler.py`), each paged and time-budgeted, and
  hands over to a fresh invocation of itself, with its phase and cursor, before its 15-minute timeout:
  `registries`, `brief_citations` and (with voc-conversations) `review_citations` (a run that names no workspace;
  a job that names one, `review_citations` alone, in its own scope),
  `items`, `form_tests`, `radar`, `boards` (an email erasure),
  `members` (an email erasure without a source), `workspace_projects`, `participants` and `email_senders` (an email
  erasure without a source), `saved_links` (the deployment's email erasure, while the move into default holds the
  saved review links), `agent_memory` (an email erasure without a source, with the engineering agents),
  `board_ballots` (an email erasure without a source; it also takes the person's fields off Radar, the agents,
  workflows, plans, personas and engineering runs, below), `raw` (a whole source), `exports` (an erasure or, since
  8.00.00, a retention window, once it reached a workspace),
  `lineage`, `workspace_lineage` and, last, `engineering_lineage` (with the engineering agents). A job that names a
  workspace walks `items`, `form_tests`, `radar`, `boards`, `workspace_projects`, `participants`, `email_senders`,
  `agent_memory`, `board_ballots`, `raw`, `exports`, `workspace_lineage` and `engineering_lineage` in its own scope
  (since 8.00.00 every workspace has its own engineering agents: its own engineering data only), never the
  memberships. A phase that does not apply ends at once.
  A deployment-wide run holds the migration lock (`migration_hold.py`) from its first step to its last; while another
  holder (a step of the move into default, [multi-workspace.md](multi-workspace.md)) has it, the run waits, bounded,
  and a daily window that cannot take it in its first invocation completes having run nothing
  (`skipped: migration_lock` on its audit row).
- `POST /settings/erasure` answers 202 `{job}`. `GET /settings/erasure` lists the newest 20
  jobs (`?cursor=<job id>`: the 20 older than that job; `next_cursor`, the next page's, null at the last; 8.00.00),
  each with its `report` (`{steps, resolved, rerun_done, outcome}`: what it still needs, what a later job or the
  deployment's owed lineage row resolved, and its badge's outcome, computed by the API with the web app's rules,
  `lambda/shared/erasure_outcome.py`, over the page and up to 50 jobs either side of it), `lineage` (the
  deployment's owed lineage: `{owing, sources, runs, runs_more, updated_at}`, null in a workspace or when its row
  cannot be read), `sources` (the sources a whole-source erasure may name, the scope's own: in the deployment, default and
  any other workspace, none in one that only holds the `default` slug;
  `null` when they could not be read, never a shorter list) and `person_sources` (the sources a
  person's erasure by source or CSV row id may name, in every scope: its profiles and its counted sources, its own
  partition only; the profiles alone when the counted read fails, none when the profiles cannot be read). The jobs
  answer whatever either list's read did. A job shows `legal_basis`,
  `deleted_items`, `deleted_objects`, `deleted_radar_items`, `artifacts_marked`, once above 0
  `deleted_workspace_items` (Workspace items, below) and `form_test_responses_deleted` and, when it kept whole-file uploads, an S3
  import's originals folder or a workspace's product documents that hold the address,
  `files_needing_review: {count, keys, more}` (a folder's key ends in `/`; `more`: the 200 keys kept are not all, and
  the job keeps no count past them). The job also shows `files_not_checked: {count, keys,
  more}`, the product documents an erasure could not judge (Workspace projects, below), and
  `engineering_runs_holding: {count, keys, more}`, the live engineering runs (at most 50 ids) that hold an ended run
  the erasure reached. Administration's erasure
  panels list each kind apart (the uploads kept, the import originals folders, the product documents and library items
  that hold the address, a project's product description and proposals that held it, by their routes,
  `projects/<id>/product-context` and `projects/<id>/product-proposals/<proposal_id>`, on a job of a release before
  8.00.00, which rewrites them instead, and the documents not checked), say when a list is cut, show every counter the job holds, and
  read a completed job that needs the operator, must be submitted again, must be erased by an account's verified
  address, owes its lineage marks or left files to review as such, with the reason and what to do (the rerun rules
  under Workspace projects and participants, below). Skipped malformed ids
  (`project_ids_malformed`) are the operator's, as malformed participant rows are: the panel asks the deployment's
  operator to look at them. A deployment erasure by email reaches every workspace, so its lists can hold keys under
  `ws/<ws>/`: those files are that workspace's, for that workspace's admins to review and act on (the deployment's
  admin passes them on; the panel shows the keys only, never the files).
- The job row (`pk=JOB#erasure`, a workspace's `WS#{ws}#JOB#erasure`) stores `value_hash`, the SHA-256 of the value.
  Since 8.00.00 an erasure by email's run and audit rows also keep `address_hash`, the SHA-256 of the address trimmed
  and lower-cased as the erasure matches it, so an earlier erasure of the same address typed in another case is read
  as the same person's; each claim of the job sets its `claimed_at`, and each run first writes a `started` row
  (`AUDIT#retention_started` / `{started_at}#{run_id}`: the run, its job, the field and the hashes, never the value),
  so a run killed before its audit row is still known (`lambda/jobs/retention/erasure_audit.py`).
  **The value itself is never stored or logged.** Each run also writes an audit row (`pk=AUDIT#retention`, no `ttl`).
  A workspace's own job (8.00.00, `lambda/jobs/retention/review_lists.py`) keeps its review lists
  (`files_needing_review`, `files_not_checked`, `engineering_runs_holding`, keys only) on its job row and in the
  workspace's own audit, one row per run (`AUDIT#WS#{ws}` / `{started_at}#{run_id}` in voc-workspaces, kind
  `erasure_review_lists`, with the run and job ids and the legal basis): its `AUDIT#retention` row keeps each list's
  `count` and `more` alone, never a key, and says where they are (`review_lists_in: workspace_audit`). When that
  row cannot be written the run's `AUDIT#retention` row still keeps the counts, says the lists are on the job row only
  (`review_lists_in: workspace_job_row`), the alarm's `RetentionRunFailed` metric is emitted
  (`error_type` `ReviewListsNotRecorded`) and the invocation fails. The deployment's own runs keep their lists whole
  on their `AUDIT#retention` row, as before.
- Whole-file archives, below the raw root of an item's own scope (`raw/`, or a workspace's `ws/<ws>/raw/`): a CSV
  or JSON upload (`csv_upload/…`, `json_upload/…`), a form import's original
  (`feedback_form/import/<form_id>/<run>.<ext>`) and a paste's whole file (`manual_import/<y>/<m>/<d>/<job_id>.json`),
  each linked from its items by their `s3_raw_uri` (`lambda/shared/retention.py` `whole_upload_key`). An erasure by
  a value that deletes one of their items rewrites the file without the erased records, or, when it cannot, keeps it
  and lists it for review ([Whole-file archives](#whole-files)). Only a whole-source erasure removes one, in its own scope: its source's CSV and JSON uploads (`delete_whole_upload`), and, with
  everything else left under the source's raw folder (`_sweep_raw`), the paste files (`manual_import`) or form
  import originals (`feedback_form`); a whole file that sweep cannot reach is listed. A key outside the item's own
  root is listed as an unknown copy and kept.
- A per-item archive is named after the item's id when that id is filename-safe (letters,
  digits, `-`, `_`) and at most 64 characters, else `h.<sha256 of the id>`
  (`lambda/shared/archive_keys.py`); the worker deletes an item's object only under that
  name. Archives written before 3.06.00 for an id that was not filename-safe or was longer
  than 64 characters were named by sanitising and truncating the id, which let two items
  share one object; the worker no longer recognises those names, so delete such leftovers
  by hand (Data Explorer cannot delete; use the S3 console with an admin role).
- An `email` erasure is case-insensitive: ingestion stores `metadata.email` and
  `metadata.submitter_email` lower-cased, and the worker matches the lower-cased value as
  well as the value as typed (for items stored before that normalisation).
- **A feedback form's test responses**. A test link's tagged response is never a
  feedback item ([feedback-forms.md → Test mode](feedback-forms.md#test-mode)): it is a row of `voc-aggregates` in a
  partition of its own, shared by every form of its scope (`pk FEEDBACK_FORM_TEST`, a workspace's
  `WS#{ws}#FEEDBACK_FORM_TEST`; `sk <form_id>#<created_at>#<response_id>`), apart from the forms partition
  (`FEEDBACK_FORM`, `WS#{ws}#FEEDBACK_FORM`) that holds each form's definition, revisions and funnel rows, so the
  worker's delete there reaches test responses alone (IAM pins a delete to a partition, never to a sort-key prefix).
  After `voc-feedback`, a run that reaches the `feedback_form` source reads those rows (a paged Query of each test
  partition, never a Scan: the `form_tests` phase, `lambda/jobs/retention/form_tests.py`)
  and deletes the ones it matches, under the same legal basis: the source's retention window (created before the
  cutoff day); an `email` erasure (the contact answer's email, ignoring case); an `author` erasure (the contact
  answer's name, exactly); a whole-source erasure of `feedback_form` (all of them). It walks the partitions the same
  run reaches feedback items in: the deployment's first, then, for a retention window or an `email` erasure, every
  listed workspace's (the platform's listing, as the workspace phases walk it); an `author` or whole-source erasure
  stays the deployment's, and an erasure in one workspace walks that workspace's only. An erasure limited to another
  source, or by `source_id` / `csv_row_id`, never reaches them. Each one first gets a tombstone
  (`AUDIT#tombstone#feedback_form`, `sk test#<response_id>`, a workspace's `<ws>#test#<response_id>` with its
  `workspace_id`; `store: form_test`, the form and response ids, no content), and is counted as
  `form_test_responses_deleted` on the job and audit rows (only when above 0). An erasure that deletes a workspace's
  test response first closes that workspace's exports, which hold its test responses, and its `exports` phase
  clears them, as for a deleted item. A test response is never cited by a document or persona, so it never starts a
  lineage pass.
- **Feedback boards.** An `email` erasure without a source (or with the source
  `feature_requests`) also reaches `voc-feature-requests`: the deployment's erasure scans the table, so it reaches
  every workspace's board rows too; a workspace's own job walks its own rows by its request listing, never a Scan.
  The person's requests and +1s are
  tombstoned (`AUDIT#tombstone#feature_requests`), their raw copies under
  `raw/feature_requests/` (a workspace's `ws/<ws>/raw/feature_requests/`) deleted (every version) and the rows
  de-identified (email and name
  removed; the request text stays; a +1, whose id derives from the email, is re-keyed under an
  id the erasure keys with a secret of its own over the request and the old id, nothing of the person, and still
  counts as a supporter). A +1 or a request that names the address as its
  customer contact (`contact_email`) gets a record of this job's (keyed by its request and a random token), its raw
  copies deleted, and that field removed while it still holds the address, its id kept. A +1's contact
  is judged on the +1 as read again (a +1 whose own address and contact both matched is re-keyed without the contact
  only while the re-read row still holds it, and loses it when the re-read row's contact is the address), and the
  re-key holds only while the +1 is as read (an edit between the read and the write is read again, at most 3 times,
  then the job fails). A row's raw folder goes whole: for a row whose contact changed since the scan, the versions the
  edit wrote, which no longer name the address, go too, so the supporter's or reporter's own submission is gone from
  the archive while the row keeps it (the version the scan matched names the address). The boards' edit routes
  write, then archive, so every matched row's folder is swept once more after its change (a re-key, a contact's
  removal, a request's de-identify), held or not, and a re-keyed +1's old id refuses a later edit; what remains, and
  only this: (a) an edit whose write lands before the change (or its attempt) and whose archive lands after the
  second sweep; (b) a version archived before a job that crashed between its change and its second sweep. Either
  copy names the address and no rerun finds it ([multi-workspace.md](multi-workspace.md)). The raw
  copies of a request or a +1 deleted before the erasure are never reached: their folder is found only through a row
  that no longer exists. A request's own tombstone is
  put only if new, so the artifacts that cite it are marked as for any erased request, and each erasure that changes
  a request also leaves its own record of each field it removes (`{request id}#reporter#{token}`,
  `{request id}#contact#{token}`). Counted as `board_items_deidentified`; artifacts that read
  such a request (`input_feature_request_ids`) are marked like for an erased review
  ([feature-requests.md → Erasure](feature-requests.md#erasure)).
- **Workspace memberships**. An `email` erasure without a source also reaches
  `voc-workspaces`: every membership row (`WS#{ws}` / `MEMBER#{sub}`) that holds the email, in any
  case, is tombstoned (`AUDIT#tombstone#workspace_members` / `{ws}#{sub}#{job}`: the workspace, the run and
  the legal basis) and de-identified: its `email` and `name` are removed and the membership stays
  (its role, `invited_by`, `joined_at`). Counted as `member_rows_deidentified`. The worker finds the
  rows with a paged Scan of the table (it has no email index), 100 items a page within the job's time
  budget, projecting the key and the email only (`lambda/jobs/retention/members.py`;
  [multi-workspace.md → Invites](multi-workspace.md#invites) says why not a look-up by account). The
  person's Cognito account is not part of the lake: deleting the user (`DELETE /users/{username}`)
  removes the account and its memberships.
- **Workspace items** ([multi-workspace.md](multi-workspace.md)). An erasure job started
  without `X-Workspace-Id` is the deployment's (a deployment admin starts it), and a person's data is erased
  wherever it is: an erasure by `email` (with or without a source) also matches every workspace's items
  (`WS#{ws}#SOURCE#…` in `voc-feedback`) in the same item scan; Administration's erasure form and its confirm
  dialog say so. Such an erasure by `author`, `source_id` or `csv_row_id` does **not**: an author is a display
  name, not unique even within one source (one display name in the deployment can be another person in a
  workspace), and an
  id is unique only within one source account or upload while each workspace has its own (the deployment's
  ticket 12345 is not a workspace's). **An erasure in one workspace** reaches them there: `POST
  /settings/erasure` with `X-Workspace-Id`, by a member admin of that workspace (a viewer or an editor 403;
  a non-member, the deployment's `admins` included, the one 404; a platform admin is not elevated on these
  routes and acts with their own membership, so a platform admin makes themselves a member admin first, in
  the platform console), writes the job row in the workspace's own partition (`WS#{ws}#JOB#erasure`) with
  `workspace_id` from the resolved membership only (a `workspace_id` in the body is dropped,
  `lambda/shared/erasure_scope.py`); one erasure per workspace runs at a time (a second start answers 409 until
  it finishes; a lock row in that partition, released when the job ends, stale after an hour). Since 8.00.00 (FX5)
  that 409 names the running erasure beside `success: false` and `error`: `running_job: {job_id, started_at, phase?,
  waiting_until?}` (`started_at` the worker's claim, else the job's creation; `waiting_until` while its exports
  phase waits, below), read from the lock and job rows and never its field, value, hash, legal basis or starter
  (`lambda/shared/erasure_jobs.py` `running_job`; rows it cannot read give the bare 409). Administration →
  Privacy & access shows a running erasure above the form ("An erasure is running (started …, …)") and says the
  same on a 409. A person's erasure in a workspace with no queued or running export takes seconds; the workspace
  stays `active` and usable meanwhile (only another erasure of it waits). And
  `voc-retention` then erases
  that workspace's items only (`WS#{ws}#…`, by `author`, `source_id`, `csv_row_id` or `email`, optionally in
  one source, which `source_id` and `csv_row_id` still require), each tombstoned first, with its Silver
  versions and raw versions as below, and its own Radar reviews and board rows (above); never the deployment's
  items, another workspace's, or the memberships. An erasure by `email` in a workspace stays in it too: that workspace's admin
  answers for its data only, and the deployment's erasure by email still reaches everyone's. The worker reads
  the row from the partition its invoke event names and fails the job (`Run failed (ValueError)`, nothing
  deleted) when the row names another workspace or none; it checks every matched
  row's partition before any tombstone; the job and audit rows carry `workspace_id` and count the items in
  `deleted_workspace_items`, and the workspace's own data_version moves. **A workspace's exports** are a derived
  copy (its feedback, members, and its current raw and Silver objects in a zip under `ws/{ws}/exports/`,
  [multi-workspace.md → Export and delete](multi-workspace.md#export-and-delete)): the moment any erasure (the deployment's by email, or one in the workspace, which does it at its start)
  first meets a workspace, before it deletes the item or changes the membership row (the export's `members/` holds
  the email), it takes the workspace's export lock (a start answers 409) and marks every queued, running or
  completed export of that workspace `erased` (no download link is signed for it again; one under way reads "The
  workspace's data was erased during the export"). Its `exports` phase, after the item scan and the memberships
  and before the lineage pass, marks them again (an export started since), aborts its open
  export upload, deletes every version of every object under `ws/{ws}/exports/`, then sweeps once more
  (`lambda/jobs/retention/exports.py`), counted in `deleted_export_objects`. An export invocation that was mid-write
  finds its row erased at its next hand-over, or right before it completes the zip (it re-checks the row then: an
  erasure that marks it after that check comes before its sweep's abort and delete), aborts its upload and deletes
  the work objects it wrote, and never completes. Since 8.00.00 the phase's last sweep waits until 16 minutes after
  the run first closed a workspace's exports and marked a queued or running export there (past an export
  invocation's 15-minute timeout; it sleeps toward it in steps and hands over when its invocation runs low), so what
  such an invocation writes after the first sweep goes too: a work object and the noncurrent version of one it
  deleted, a large zip whose completion ran past the first sweep, and a killed invocation's open parts and work
  objects. A run whose closes marked no queued or running export (the workspace has no export, or only completed,
  erased or failed ones: no invocation can write there after the first sweep) neither waits nor sweeps again
  (8.00.00, FX5: before, every person erasure in a workspace took 16 minutes). While it waits, the job row carries
  `phase: exports` and `waiting_until` (removed after), the job list shows it, and the worker logs one
  `retention_exports_wait` line (`waiting_until`, the live exports marked); each phase start logs one
  `retention_phase` line (phase, job id, generation, `elapsed_ms`; no value or hash). The erasure holds the workspace's export lock from its first mark until after its last sweep, so no
  export starts meanwhile (a start answers 409, "An erasure is running in this workspace"): each hand-over renews
  it and marks any export that slipped in, so it never goes stale while the run is under way. A run that fails
  before its exports phase leaves the lock to go stale (an hour). An erasure in one workspace closes, and its
  exports phase then deletes, that workspace's exports even when it matches nothing there (the close comes before
  the scan). A daily
  retention window runs it too (8.00.00): a workspace whose item the window deleted has its exports closed before the
  item goes and deleted by the window's `exports` phase, as for an erasure; a workspace it deleted nothing of keeps
  its exports. A job that already finished keeps its
  outcome: a repeated invocation that fails never turns a completed workspace job into failed. A **whole-source erasure** in a
  workspace other than default is the workspace's own: its admins name one of the sources it counts or profiles, the job row is the workspace's
  (`WS#{ws}#JOB#erasure`, under its one-live-erasure lock, never the deployment's source lock), and the worker erases
  that workspace's items of the source, their objects, its uploads of it, its form test rows for `feedback_form`, its
  exports marked `erased`, then sweeps `ws/{ws}/raw/<source>/` and `ws/{ws}/silver/<source>/`; default's, the
  deployment's and every other workspace's copies stay, and the move into default never reaches it. In a workspace
  that holds the `default` slug without being the move's own default it is refused (400) before anything is read.
  **The default workspace's own whole-source erasure**, once the deployment has moved into it (default `active`, the
  move's freeze lifted, and default being the move's own default, not a workspace that only took the slug: the
  worker checks again, `_named_workspace`): its admins name one of its own sources (its profiles and its counted
  sources), the job row is default's (`WS#{d}#JOB#erasure`, under its one-live-erasure lock), and the worker erases
  default's items of the source (their objects and default's own CSV / JSON uploads of the source with them; its
  counters through the aggregator's REMOVE path), default's form test rows for `feedback_form`, then sweeps
  `ws/{d}/raw/<source>/` and `ws/{d}/silver/<source>/` (for `s3_import` the raw folder is listed, never deleted).
  While default migrates, the deployment's job reaches its copies instead. **After the move, until the move's cleanup
  removes the deployment's originals of default's items, erasing a whole source of default takes two jobs:**
  default's own and the deployment's whole-source job of the source, run before the move's freeze (a deployment
  whole-source erasure past the move answers 409 `moved_into_default`). A workspace's job never blocks the
  deployment's whole-source erasure of the same source. **A
  workspace's job reads no Scan except in two fallbacks** (`lambda/jobs/retention/item_walk.py`): it
  reads its own workspace's index partitions of `voc-feedback`, filtered there by the Scan's own filter
  (`shared/retention.py` `erase_filter` in the workspace: both indexes project every attribute) and returning their
  keys only (`Select` `SPECIFIC_ATTRIBUTES`). By `source_id` (always with its source) that is one Query of
  `gsi4-by-feedback-id` at `WS#{ws}#FEEDBACK#{id}`, the id the processor keys the review by
  (`shared/feedback_keys.py`), its cursor `{id_start}`; by `author`, `csv_row_id` or `email`, the category
  reprocess's day walk: one Query of `gsi1-by-date` per `WS#{ws}#DATE#{day}`, from the UTC day before the
  workspace's `META` `created_at` to today, its cursor `{day, start}` handed over like any other. Each hit is read
  again from the table with one strongly consistent GetItem and decided on the row as that read returns it: only a
  row that still matches the job (`erase_matches`, the Scan filter's own rule, which a test holds equal to it) is
  tombstoned and deleted; a row whose author, source or address changed since the index read, or that was deleted
  meanwhile, is left, and a row the index's filter rules out is never read again. The delete itself is unconditioned:
  a row changed between that read and its delete is still deleted, as with the Scan. Such a job's
  `scanned` count (on its job and audit rows) is its index hits, the rows the index's filter matched, not rows of the
  table. What it costs: a Query is billed on the full size of the index items it reads, filtered or not (both
  indexes project every attribute), so keys only saves the bytes returned, not read units: the walk reads every
  review of the workspace once from the index (eventually consistent; one Query a day the workspace has existed, a
  workspace a year old about 365) and only the hits again from the table (strongly consistent); by source id, one
  Query of the review's id partition and a GetItem per hit, whatever the table's size. **Consistency**: neither read
  is consistent at the index. The deployment's Scan reads eventually consistent pages too (`_scan_page` sets no
  `ConsistentRead`), and the walk adds the index's replication lag; each hit is decided on the row as a strongly
  consistent read returns it. **The re-read** (since 8.00.00): once the walk reaches its end it waits a second
  (once a job) and reads again what a late write or the index's lag could have kept from it, by source id the id
  partition, by the day walk yesterday's and today's partitions (UTC), each hit decided the same way (a row already
  erased is gone, one that no longer matches is left); one more Query of the id partition, or two days' Queries. So a
  review written to today or yesterday after the walk read that day, one written just before the gsi4 Query but not
  yet in gsi4, and one whose matched attribute (author, source id, CSV row, address) changed into the erased value
  within the index's replication lag are erased too. What remains: a review written, or reaching the index, after the
  re-read read its partition, and one whose processing day is older than yesterday that reached the index more than a
  day late, left for the next erasure (as a review written behind a Scan's pages was); a review with no `gsi1pk` is on
  no day, one with no `gsi4pk` on no id partition (none is written so: only the processor's first put stamps them,
  tested both ways). The two fallbacks Scan the table: a job handed over with a Scan cursor finishes as it
  started, and a workspace whose `META` names no `created_at` (no first day; or voc-workspaces not configured: each
  logged with its own warning, and the job and audit rows say `workspace_item_scans: 1`). The deployment's
  erasures, an erasure by email that reaches every workspace included, and the retention window Scan the table.
  `GET /settings/erasure` with the header lists that workspace's newest 20 jobs, and older ones by `cursor` (a Query
  of its partition, one more for a later page's newer neighbours)
  and its own sources; without it, the deployment's jobs. Inside a workspace, Administration sends the header for an
  erasure by author, source id or CSV row, and for one by email until the deployment has moved into default (once
  moved, an erasure by email is sent as the deployment's, which reaches every workspace), and lists that workspace's
  jobs. A whole-source erasure is sent naming the workspace in one other than default (the panel says it erases from
  that workspace only, for its admins by their membership; before the move a deployment admin may pick the
  deployment's own data instead, sent without it), inside default named by default's id once moved, else without it
  (`frontend/src/components/SourcesManager/erasureScope.ts`). A **retention window** reaches workspace items too:
  the windows are one set for every scope (the platform's retention defaults). A workspace's messages are processed under the workspace's
  own source profiles (their PII policy, restriction, defaults and tags; a source the workspace saved no profile
  for takes the workspace's own default, `redact` until its admins save another, never the deployment's profile), but a workspace's profile sets no window (the settings API
  refuses one), and at ingestion it carries the platform's window for its source, so a source with a window
  keeps no whole-file original there either (the window deletes item by item) and the platform's window
  binds the workspace's items. Each one is tombstoned first,
  in the same partition as the deployment's (`AUDIT#tombstone#<source>`, which the audit-row guard
  protects; a `WS#{ws}#…` partition would be outside it) with the workspace in its sort key and row
  (`sk <ws>#<feedback_id>`, `workspace_id`), so two workspaces' copies of one source item and the
  deployment's never share a tombstone. Then the item goes with its own copies, all under its
  workspace: every version of its raw objects under `ws/{ws}/raw/…` and every kept Silver version under
  `ws/{ws}/silver/<source>/<feedback_id>/`. A workspace item follows its `s3_raw_uri` only under its own
  `ws/{ws}/raw/` (a deployment item only under `raw/`), so no item reaches another scope's objects. A row
  whose partition starts `WS#` but names no workspace is never handled as the deployment's, nor deleted or changed:
  every run skips it (since 8.00.00 an erasure as well as the daily retention run; a feedback item, a Radar review
  and a board request or +1 alike) and goes on, so one corrupt row never fails every erasure that matches it. The
  run counts it (`unscoped_rows_skipped` on the job and audit rows, shown in Administration; it may count a row more
  than once across a hand-over, above 0 is what matters) and prints `RetentionUnscopedRowsSkipped`, which the
  `retention-runs` alarm sums. **Runbook:** a job or retention audit row with `unscoped_rows_skipped`, or that alarm,
  means such a row exists: find it (a Scan of `voc-feedback`, `voc-radar` or `voc-feature-requests` for a `pk` that
  starts `WS#` but has no `ws_` + 26-character id after it) and remove it by hand, then run again the erasures whose
  value it holds (it is the only row they left). The job and audit rows count workspace items in `deleted_workspace_items` (part of
  `deleted_items`, shown once above 0, also in Administration). The deployment's lineage pass finds no workspace
  item: its lookup is by `{feedback_id}` tombstone keys, a workspace tombstone's is `<ws>#<feedback_id>`, it
  reads the deployment's own projects only (through their registry and each project's partition by
  Query, only once the run's `registries` phase found the backfill's marker and every live project
  listed: otherwise the run deletes as usual and owes the pass, in one row, `JOB#retention` / `LINEAGE_OWED`, that the
  next run with complete registries replays, deleting anything or not, and clears; never a Scan), and a run that
  deleted only workspace items does not read them. Such a run marks the workspace's own artifacts instead (`workspace_lineage`): for
  each workspace whose item it deleted (every listed workspace once it de-identified a board request, or reached more
  than 500 workspaces), every project its registry lists (a deleted one too: its rows stay until its delete sweeps
  them) and its persona library, each project's rows by Query, a review looked up by that workspace's tombstones and
  a board request by the deployment's, never a Scan (`lambda/jobs/retention/lineage.py`). **The deployment's
  whole-source erasure does not reach workspace items** (but the copies in a default workspace still migrating): it
  is a request about the deployment's own source.
- **Workspace projects** ([multi-workspace.md](multi-workspace.md#the-project-plan-phase-3)). An
  `email` erasure without a source (the deployment's, over every workspace the platform lists, or one workspace's
  own, over that workspace) also reaches the addresses in the workspaces' projects: a review link's audience loses
  the address (its domains stay, and a domain may still admit the person; a link left admitting nobody is revoked);
  a review-link reviewer's comment threads and replies lose the author's email, email digest and name (a reviewer's
  name is removed, not relabelled; the text stays, but since 8.00.00 the address itself is taken out of every
  thread's and reply's text, whoever wrote it: the literal, case-insensitive, becomes `[removed]`, counted in
  `free_text_redacted`; a name in the text is not searched); any other name field that is the address
  (a member's or persona's author name, a resolver's, a link's creator or revoker, a persona research note's author)
  becomes "Team member"; a project's `owner_email` and the `members` entries whose email or name is the address lose
  them (the address and name are removed; the sub stays: an access entry, or a thread author's id). Each change is
  recorded before and after (`AUDIT#tombstone#workspace_projects`), any change closes the workspace's exports, which
  the `exports` phase deletes, and the job counts `project_rows_deidentified` (and `project_ids_malformed`, ids it
  skipped). A row that keeps changing fails the job: run it again (every step is idempotent). Its product documents
  (`ws/<ws>/projects/<id>/product_docs/`): one whose filename, text upload or extracted text holds the address is
  listed in `files_needing_review` (and closes the workspace's exports); one it cannot judge (an image, never
  extracted, its folder listed once; another kind of upload; text not readable or too large; a record pointing outside
  its folder, its folder listed) is listed apart in `files_not_checked`, counted in `product_docs_not_checked`. Its
  product description and product proposals lose the address as the deployment's do (below), the names of the
  sources an extract left out included. Each
  list keeps at most 200 keys and says `more` when there were others. No file there is changed. A document not
  checked closes the workspace's exports too (8.00.00), since it may hold the person's data and an export copies it:
  the `exports` phase deletes them as for a match.
  The rows are found by Query of each workspace's project and link registries, never a Scan
  (`lambda/jobs/retention/project_people.py`).
- **The deployment's own projects** ([multi-workspace.md](multi-workspace.md#the-project-plan-phase-3)). The
  deployment's `email` erasure without a source reaches its own projects first, the same way and by the
  same code: every review link (a revoked one too), every comment thread and reply (a project deleted on
  7.09.05 or earlier too: its delete left its threads; the delete now removes them), every project `META` and persona research note, each change recorded before and after
  in `AUDIT#tombstone#deployment_projects` (the deployment's projects have no export to close). The projects, links
  and comment partitions are found through three registries the stores write (`PROJECT_IDS`,
  which a project's delete keeps, `DOCSHARE_IDS`, `COMMENT_SERIES_IDS`); the backfill lists what was made before
  them (`voc-datalake/scripts/projects/backfill_review_registries.py`; docs/deployment.md, "The review registries'
  backfill"), and no Scan finds
  the rows instead. Every run of the worker that names no workspace starts with its `registries` phase: the
  backfill's marker, then a check that `PROJECT_IDS` lists every live project on `gsi1-by-type`. This erasure fails
  there, by name, before it deletes anything: `ReviewRegistriesNotBackfilled` (its row: ask the deployment's operator
  to run the backfill with `--apply`, then run the erasure again) or, on a gap, `ReviewRegistriesIncomplete`
  (`--unmark`, then `--apply`). Every other run deletes and owes its lineage marks instead (above;
  docs/deployment.md, "The review registries' backfill"). The check cannot see an unlisted review link, an unlisted
  comment series or an unlisted deleted project: by design, the registries are the source of truth (each registry row
  is written in the same transaction as the row it lists, so only a writer of 7.09.05 or earlier, or a VocApiStack-only
  rollback to one, leaves a row unlisted, and the backfill's `--unmark` then `--apply` lists it); the marker is read
  again at each invocation's start.
  It reaches every row the stores had written when it read that part (provided every writer since the backfill ran a release newer than 7.09.05: a VocApiStack-only rollback to 7.09.05 or earlier, or a bundle imported from a checkout of 7.09.05 or earlier, breaks this until `--unmark`; since 8.00.00 every series is read once more at the end of its scope's walk, so a thread written to a series after
  its walk is de-identified too; one written after that re-read is the next erasure's). A
  product document is judged by its extracted text, whatever its kind (a PDF's text, an image's description): one
  whose text holds the address is listed in `files_needing_review`, one with no text yet (pending, failed) in
  `files_not_checked`; the file and its text are never changed. Since 8.00.00 its record's own text (its filename, a
  link's address, final address and title) loses the address, which becomes `[removed]` (the literal address,
  case-insensitive; the words around it stay), before its file is judged. A product proposal (an extract of the
  sources: `PRODUCT_PROPOSAL#` rows) holds its sources' words and names: since 8.00.00 the address is taken out of
  its field values, the form's values they were proposed against, notes, quotes, questions and source names (those of
  the sources it left out too) the same way, and of the product description's (`PRODUCT_CONTEXT`) text fields, typed
  or accepted from a proposal alike (each cut to its field's length); before, each was only listed for review by its
  route. Each change is recorded before and after in the projects walk's audit partition (`kind` `product_doc`,
  `product_proposal`, `product_context`, ids only), the workspace's exports closed first, and counted in
  `product_texts_redacted` (`lambda/jobs/retention/product_text.py`). A source's delete takes only its quotes out of
  every proposal. The Product tab's sources are product documents too: a PDF, DOCX or PPTX upload
  is kept under `projects/<id>/product_docs/source/` (read on the projects API's assist twin, not by the S3
  extractor), and a link's page and typed or spoken answers have no upload of their own; every kind's text is under
  `projects/<id>/product_docs/extracted/`, the text an erasure reads, and a source's delete removes it with every version of its
  upload. The job row of this erasure says whether it walked the deployment's projects
  (`deployment_projects_walked`) and how it found their rows (`deployment_rows_found`: `registry`): run
  again every erasure by email without a source created before the upgrade from 7.09.05 or earlier finished, or whose row does not say `deployment_projects_walked: true`. Not reached:
  a project bundle's files an operator exported (they copy reviewer addresses: delete a bundle once imported, and
  import bundles only from a checkout newer than 7.09.05, whose importer lists the project and its series); a
  prototype pin written before 8.00.00 whose prototype row and pin form were both deleted, until its form is listed
  (below); a deleted project's product
  documents folder is listed as not checked (an object its delete could not remove outlives its record; since 8.00.00 the delete records how many of each kind S3 refused on the project's tombstone, `objects_left`, and sweeps again on the projects API's assist twin, up to three times over about a minute and a half, recording `objects_cleared_at` or what is still left, logged and counted as `ProjectObjectsLeft`: `lambda/shared/project_object_retry.py`); and the threads and links of a project deleted
  on 7.09.05 or earlier stay until an erasure or the one-off sweep
  (`voc-datalake/scripts/projects/sweep_deleted_project_reviews.py`, multi-workspace.md); a project deleted
  since takes them with it.
- **Prototype pins' replies** ([multi-workspace.md](multi-workspace.md#the-project-plan-phase-3)).
  In 7.09.05 and earlier a member's reply to a tester's pin named them by their username, else their address. The same
  erasure by email without a source (the deployment's, and a workspace's own in its own scope) walks, as part of the
  projects walk, the pins of each walked project's prototypes (its `PROTOTYPE#` rows) and of every pin form the
  scope's forms partition keeps (`FORM#pf_…`, which a project's or a prototype's delete leaves, so a deleted project's
  pins are reached too), then (8.00.00) of every pin form the scope's pin form registry lists (`PIN_FORM_IDS`, a
  workspace's `WS#<ws>#PIN_FORM_IDS`: the public submit lists a form there before its first pin, so a form whose row
  the forms page deleted and whose prototype is gone is still reached), each form's pins read once (a prototype's
  form only when neither the forms partition nor the registry holds it, a registry entry only when the forms partition
  does not), by Query, never a Scan: a reply whose `name` is the address (case-insensitive, or its first
  120 characters) becomes "Team member", its text and writer id kept, each change recorded before and after in the
  projects walk's audit partition (`kind` `pin`) and counted in `pin_replies_deidentified`. A workspace's pins
  (`WS#<ws>#PINS#…`) are reached through the workspace layer only. Not
  reached: a pin written before 8.00.00 whose prototype row and pin form were both deleted, until
  `voc-datalake/scripts/workspaces/pin_form_ids_backfill.py --apply` has listed its form; a name a reply's text holds (since 8.00.00 the
  erased address itself leaves every reply's text, counted in `free_text_redacted`); a project bundle that copied pin replies, names included, onto an operator's machine.
  The deployment's job says `pins_walked: true` once its walk has reached every pin it can: submit
  again an erasure by email without a source whose row does not say so, if the person replied to pins on 7.09.05 or earlier.
- **Participants** ([multi-workspace.md](multi-workspace.md#the-project-plan-phase-3)). An `email`
  erasure without a source also reaches `voc-participants`, after the boards and the projects (phase
  `participants`): the address, trimmed and lower-cased as the participants' address guard holds it, is looked up in
  the deployment's scope and in every workspace the platform lists (a workspace's own erasure: its own only), never a
  Scan: per scope one read of the guard and one Query of its people index (so a half-erased person is found, beside a
  newer person's guard too), and for the deployment's erasure one read of each workspace's saved row (three reads per
  listed workspace); each person found is erased exactly as `DELETE /participants/people/{id}` erases them
  ([participants.md → Erasure](participants.md)), under the job's legal basis, with the participant's tombstone and
  delete record first (their actor the job: who started it, `kind` `erasure`, the job id), and a workspace's exports
  closed first and deleted by the `exports` phase (an export may hold the person). The ids are saved before any is
  erased, in the job's partition (`PARTICIPANTS#<hash of the address>`, a set of `<scope>#<person id>`, its `ttl` 30
  days after its last save, removed by the table's TTL, usually within a few days after its `ttl`), and each is taken
  off once erased, so an erasure that failed after a person's guard went is finished, by id, by the next erasure of
  the address (the deployment's erasure also reads each workspace's saved row); a person found already gone has the
  tail of a cut erasure finished first (its late memberships, each list's count down by one, and in a workspace the
  guard's index row, unlisted while no guard of the address is back). An emptied row's `ttl` is brought to a day
  ahead. A person the participant erasure refuses (one a consistent read still finds after the erasure answered "not
  found" twice: a refusal that does not clear within the run), and a guard's index row every try to unlist conflicted on with no guard back, are saved again,
  counted (`participants_not_erased`, `participant_index_rows_kept`), and do not stop the job. Since 8.00.00 the
  worker tries them again itself once its walk has ended, at most two more passes (`RETRY_ROUNDS`,
  `lambda/jobs/retention/participants.py`; the counts are those its last pass left, so one that clears leaves the job
  complete). Still refused after them, the job's row says `participants_complete: false`; every later erasure of the
  address tries them again, and an admin of the job's scope may resolve the job instead, with a reason
  (Administration → Privacy & access, the job's "Resolve with a reason", or
  `POST /settings/erasure/{job_id}/resolve-participants {reason}`; `lambda/shared/erasure_resolution.py`): the
  resolution is recorded first, put once (the deployment's `AUDIT#erasure_resolutions` / `{job_id}` in voc-aggregates,
  a workspace's own `AUDIT#WS#{ws}` / `{finished_at}#{job_id}`, kind `erasure_participants_resolved`, sorted at the
  job's finish, its `at` the resolution's time: a retry or a second admin finds the row and goes on with it; the job, its field, its legal basis as the
  job states it, the reason, who, when and the participants' counts, never the address), then the job row gets
  `participants_resolution` `{by, at, reason}`, and the panel asks for no participants rerun. The reason follows the
  legal basis's rules (at most 300 characters, no personal data). `participants_complete` stays false beside it: it
  says what the worker did, the resolution what the admin decided. A completed job only, never one resolved already
  (409); in a workspace its member admins, never a delegated caller. Any other error fails the job,
  the ids still saved. The job also counts `participants_erased` and `participant_guards_malformed` (a guard, index
  or saved row naming no person, skipped; a non-zero count also leaves `participants_complete: false`,
  as a skipped saved row may still name a person whose tail stays), and every email
  erasure without a source says `participants_walked` (false for the deployment's erasure without voc-workspaces) and
  `participants_complete` (the job's API view returns them). Run again every erasure by email without a source whose
  row does not say `participants_complete: true` and holds no `participants_resolution`; that field speaks for voc-participants only, and the deployment's own projects'
  rule (`deployment_projects_walked`) still applies beside it. A workspace's own erasure is run again by that workspace's
  admin; the deployment's erasure only where the deployment has its own request for the address. Malformed, an
  operator first: a non-zero `participant_guards_malformed` needs an operator to inspect the guard, index or saved row
  and mend it, or erase by id the person it names, before the erasure is run again (a rerun does not mend it; the job
  reads complete only once no malformed row remains). Refused or kept, run again: a refused
  person or a non-zero `participant_index_rows_kept` needs only the erasure run again (it tries a kept index row
  again; one it reports kept again stays for an operator). The same scope rule holds for both. A board
  promote running meanwhile reads each +1 again before and after it writes a person, so it never adds the person back
  (since 8.00.00, [feature-requests.md](feature-requests.md)).
  A board supporter, or a +1's customer contact, promoted to a list is a participant too: the `boards` phase first
  re-keys the person's +1s without the address and removes a matching `contact_email` from a +1 or a request, so a
  later promote cannot make them a participant again. A person erased by id (since 8.00.00) starts the boards erasure of their stored address first, so their +1s are re-keyed too ([participants.md](participants.md)).
  An ask's sender: the deployment's erasure, once its people are walked, reads the asks' listing (one Query page of
  100 asks a step, their keys and `created_by_email` only, never a Scan) and, for each ask whose sender's address is
  the erased one (any case), writes the job's record first (`AUDIT#tombstone#asks` / the ask id: the job, its legal
  basis, the field, its time as `deidentified_at`, no address) and then removes `created_by_email`, only while the
  ask still holds it; counted as `ask_senders_cleared` (the panel lists it). The send job reads the address before
  each email, so an ask still sending sends its later emails without a Reply-To (but one whose read came just before
  the removal); emails
  already sent keep it (an email cannot be recalled). Every workspace's asks are reached too: a workspace's own job
  walks its `WS#<ws>#ASKS` listing, and the deployment's job walks each listed workspace's after its own; a workspace
  ask's record names its workspace. Load: every erasure by email reads every ask its scopes keep (no TTL),
  `ceil(asks / 100)` steps a listing, each page billed on the asks' whole items: 10,000 asks are about 100 steps and a
  few thousand read units. An
  erasure by email made on 7.09.05 or earlier left the address on the asks: run it again.
- **The engineering agents** (on by default; `-c engineeringAgents=false` leaves them, and these phases, out;
  [multi-workspace.md](multi-workspace.md#the-project-plan-phase-3)). Since 8.00.00 every workspace has its own
  engineering agents, keyed by its id, beside the deployment's own engineering scope (`default`, or the default
  workspace's id once the deployment has moved into it). The deployment's erasure walks the deployment's scopes, then
  every workspace the platform lists, each once, in an order a hand-over keeps (`lambda/jobs/retention/engineering_scopes.py`:
  the listing a page at a time, as every other workspace walk of the job; a workspace renamed or created meanwhile is
  walked again, harmlessly); a retention window walks the workspaces whose items it deleted; a workspace's own erasure
  walks its own engineering data only. The `engineering_lineage`
  phase removes an erased review's id from an engineering run's `feedback.ids` and
  from an issue's run claim (`feedback_id`), each marked `erased_evidence`, by the tombstones of the run's own scope
  (the deployment's runs: the deployment's and, once the scope is the default workspace, default's; a workspace's
  runs: that workspace's alone), in every erasure: it looks the ids up under every source a run ever deleted from, so running an older
  erasure again reaches the ids it left. An erasure by email that has not settled the engineering runs (below) holds
  its ids until a job of the same address that walked that scope does. Every erasure by email without a source also
  erases the person
  from the agents' memory (`agent_memory`), in each scope it walks: the address is looked up in the user pool (`AdminGetUser`, at most two
  calls: as typed, then lower-cased; `lambda/jobs/retention/directory.py`), and only an account whose verified email
  it is is taken; that person's memories
  are erased under the job's legal basis, their tombstone first (and a delete record when anything of theirs is
  deleted). The tombstone is a lasting refusal, also for a person the memory never held: the memory never learns them
  again (the deployment's erasure: in every workspace's memory; a workspace's own erasure: in that workspace's alone,
  its tombstone keyed by the workspace's id). An admin of the tombstone's scope lifts it, since 8.00.00, with a
  reason (Administration → Privacy & access → Erasure, **Agents' memory: lift a refusal**;
  `POST /settings/erasure/agent-memory-lift {email, reason}`, shared/erasure_lift.py): the deployment's admins its
  deployment-wide tombstone, a workspace's admins that workspace's own, never a delegated caller. The address is
  resolved as the erasure resolves it (a verified account only); the lift is recorded first (the deployment's
  `AUDIT#erasure_resolutions`, a workspace's `AUDIT#WS#<ws>`: the person's hash, the tombstone's key and time, the
  reason, who, when, never the address), then put once as its own row
  (`AUDIT#tombstone_lift#agent_memory_person` / the tombstone's key, shared/agent_memory_lifts.py). No tombstone is
  changed or removed (TENETS.md D4): the memory reads the chain by key, the tombstone, its lift, then the tombstone a
  later erasure writes after that lift (`<sha256>#<lifted at>`), so an erasure of a lifted person refuses them again
  (a re-run of one writes nothing). The
  job row counts `engineering_rows_marked`, `agent_memory_people_erased` (rows deleted), `agent_memory_people_refused`
  (the tombstone only) and `agent_memory_accounts_not_erased` (an account holding the address unverified, which is not
  erased; the memory's counts on the deployment's job only), and says `agent_memory_walked` and `agent_memory_complete`: run again every such erasure whose row does not
  say `agent_memory_complete: true`. Not reached: an account deleted, or whose email an operator changed in the
  Cognito console, before 8.00.00 or `scripts/retention/remember_identities.py` remembered it (below, "The person's
  accounts"); an account whose email is unverified (also
  erase by the account's current, verified address); on a pool made before
  #105 an address stored in a spelling other than the typed or lower-cased one (erase with the stored spelling); the
  migrating default's own erasure before the cut-over (its id is one of the deployment's scopes, M2's copies, which the
  deployment's erasure walks). Cost: the deployment's erasure by email reads, per listed workspace, its claims
  partition and one runs list per month since 2026-11 (the lineage pass, and the actors walk below), and per person
  one Query and one conditional put of the memory (most workspaces hold none of the person's rows).
- **The prioritization ballots** ([prioritization.md](prioritization.md#storage)). An erasure by email
  without a source (`board_ballots`) resolves the address in the user pool as the agents' memory does (`AdminGetUser`,
  at most two calls: as typed, then lower-cased; a verified email only). The account's `sub` is saved first in the
  job's own scope (`BOARD_BALLOTS#<sha256>` in its job partition), so a job cut short is finished by the next erasure of
  the address in the same scope (a workspace's job: that workspace's next erasure), even once the account is gone. The
  deployment's erasure walks the deployment's board (`PRIORITIZATION`, and since 8.00.00 its ballots' own partition
  `PRIORITIZATION_BALLOTS`, both until the board's ballots are moved) and every listed workspace's
  (`WS#<ws>#PRIORITIZATION`, `WS#<ws>#PRIORITIZATION_BALLOTS`): every one, not only the person's current memberships, because a former member's ballots
  stay on a board they left. A workspace's own erasure walks that workspace's board only. **Each ballot of the person
  (`BALLOT#<row>#user:<sub>`) is deleted**: one DeleteItem, conditioned only on the ballot still existing (one saved
  since its read goes all the same; one gone meanwhile is left uncounted). **The team's scores and a row's
  `reviewer_count` change accordingly**: the board's read counts without the person's vote, and a row left with no vote
  reads as the read defines (its legacy pre-ballot value counts again if it has one, else it reads as never scored). A
  row's `first_ballot_at` and `ballot_writes` are untouched. A row's `lineage_ack.acknowledged_by` naming the sub is
  removed (a missing `acknowledged_by` marks an erased acknowledger; the mark, which is about the set, stays), and the
  scoring setup's `updated_by` becomes "Team member" where they saved it; in the same conditioned
  update their `acknowledged_at` and `updated_at` are cut to the day. The editor is matched by the sub the setup
  keeps beside its label (`updated_by_sub`, never shown to a reader), so a colleague of the same name keeps theirs;
  a setup saved before that sub was kept holds a label only: since 8.00.00 a label that is the person's username
  (stripped and cut to 128 characters; a username is unique in the user pool) becomes "Team member" the same way, in
  one update conditioned on the label as read and no sub kept since; a label that is only their directory name, which a
  colleague may share, is left unchanged and listed on the job's review list by its route (`prioritization/config`,
  `ws/<ws>/…`), shown in the erasure panel with what to do (if it was this person, open that setup and save it, from
  inside its workspace for a workspace's: the label becomes the saving admin's). A name changed since is missed. **The erasure is
  recorded**: one record pair per job in `AUDIT#tombstone#prioritization`, `ballots#<job>` (a workspace's own job:
  `<ws>#ballots#<job>`) before its first change and `ballots#<job>#done` at the phase's end, both put only if new,
  naming nothing but the job and its legal basis (no board, row, person or count: the trail does not say which boards
  the person voted on). What still links, outside the trail: the job's total (whoever holds the address learns how many
  ballots the person had), a comparison of the boards before and after (point-in-time recovery, an export: which rows'
  `reviewer_count` dropped), and on a board the marks of an erased person's labels (a lineage acknowledgement without
  its acknowledger, a setup reading "Team member", each with a day-only time). The job row keeps the totals:
  `board_ballots_erased` (a lower bound if a listing re-walk reaches a board twice, which then finds nothing more)
  and, on the deployment's job, `board_ballots_accounts_not_erased` (an
  account holding the address unverified, not taken for the person); it says `board_ballots_walked` and
  `board_ballots_complete`. A workspace's own job treats such an account exactly as no account (no count, complete):
  the directory is the deployment's, and any signal would tell the workspace's admins about a deployment account; the
  deployment's own erasure owns that case. What a workspace's own erasure does show its admins, on their own board only: whether the address's verified account voted, acknowledged a row's lineage or edited the setup there (a `reviewer_count` that drops, an acknowledgement cut to the day, a setup label that becomes "Team member"). Run again every erasure whose row says `board_ballots_complete: false`. The
  table's point-in-time recovery keeps the deleted rows for up to 35 days, as for every erasure. **An erasure by email
  finished on 7.09.05 or earlier never reached the ballots**: run it again. A user delete removes no ballot, but since
  8.00.00 an erasure by the address still finds a deleted account's sub (the users API remembers it, "The person's
  accounts" below) and deletes its `user:<sub>` ballots. It finds no account and no saved sub only for an account
  deleted before 8.00.00 or in the Cognito console, or one whose email an operator changed there before
  `scripts/retention/remember_identities.py` ran: it then reads `board_ballots_complete: true`, and that account's
  `user:<sub>` ballots stay. Such a ballot holds no address, only the scores and the sub of an account
  that is gone, so nothing in it names the person; no script lists them (the owner's decision of 2026-12-28, G64).
  Without a user pool (`USER_POOL_ID`
  empty) the phase does not apply; every build hands the worker the pool. Erasures by author, source id,
  CSV row or of a whole source never reach a ballot. Cost: every page of every listed workspace's board is read once per
  deployment erasure that names a person. Not reached: the setup's `updated_by` after the
  account is deleted (the name travels with the job, it is not saved).
- **The person's accounts** (since 8.00.00, `lambda/jobs/retention/accounts.py`,
  `lambda/shared/erasure_accounts.py`, `lambda/shared/identity_rows.py`). The deployment's erasure by email without a
  source ends its people phases with `accounts`: the job's record first (`AUDIT#tombstone#accounts` / `<job>`, the job
  and its legal basis only), then one call to the users API (`voc-users-api`, by name), which acts only for a running
  erasure job of that address and deletes the person's app-pool account exactly as `DELETE /users/{username}` does
  (its workspace memberships removed and audited, a platform admin's revoke recorded), under the same rules: the last
  enabled administrator, the last enabled platform admin and a workspace's last admin are KEPT, counted in
  `accounts_refused` (delete them from Administration → Users once the rule no longer holds), and the board pool's
  account of the address (the feedback boards' and review links' sign-in), counted with the app's in
  `accounts_deleted`. A workspace's own erasure never deletes an account (an account is the deployment's). Who the
  address names: the user pool's verified account, and every account the users API remembered for the address
  (`IDENTITY#<sha256 of the address>` / `<sub>` in voc-aggregates, with the username: written when it creates an
  account and before it deletes one, no `ttl`), so the phases that reach rows keyed by a sub or a username (the agents'
  memory, the ballots, the person's own conversations and memories, the people fields) still find a deleted account,
  or one whose email changed since it was remembered. The erasure forgets the address's rows once the accounts phase
  has run. A signed-in person can change their own address only through Cognito's own API (no screen or route
  changes one): Cognito requires the required `email` to stay writable on a client, so both pools instead keep the
  original address active until the new one is verified (`lib/stacks/core-auth.ts` `selfWritableAttributes`,
  `KEEP_ORIGINAL_EMAIL`). An erasure by an address its owner changed that way after the person was last remembered is
  the named residual. The accounts that exist when a deployment upgrades are remembered once by
  `scripts/retention/remember_identities.py` (`--user-pool-id <the app pool> --apply`; a dry run counts them first).
  Not remembered: an account created and deleted in the Cognito console, or whose email an operator changed there,
  before that script ran.
- **Room votes** (since 8.00.00, `lambda/jobs/retention/room_ballots.py`). A room vote's ballot
  (`BALLOT#<row>#anon:<ballot id>`) holds no person key; its optional `display_name` is the voter's own text. The vote
  page shows the voter the ballot's id once it is recorded, and an erasure with `field: ballot_id` and that id (32
  characters, never with a source; a workspace's admins in their workspace) deletes it: the deployment's job on its own
  board and every listed workspace's (the migration's copy in `default` among them), a workspace's own job on its own
  board, one conditioned delete each, the job's record first (`AUDIT#tombstone#prioritization` / `room#<job>`, then
  `…#done`, naming nothing but the job and its legal basis), each workspace's exports closed before its ballot goes;
  counted in `board_ballots_erased`. Such a job walks only the boards and the exports.
- **Radar's savers and requesters** (`lambda/jobs/retention/person_fields.py`). The same walk
  takes the person off each scope's Radar rows that record who saved or started them, as that scope's board ends:
  `updated_by` on `SETTINGS#radar` / `config` and `brands` (the saver's username or `sub`) and `requested_by` on
  `RADARSCAN` / `LAST` (the `sub` of who pressed "Scan now"). Each is REMOVEd, conditioned on its still naming the
  person; the rows' other fields stay. It matches the saved `sub` and the account's username (carried in the walk's
  cursor, never saved), never the directory `name`. The job counts `radar_people_fields_cleared`, and
  `board_ballots_walked` / `board_ballots_complete` cover these rows too. **An erasure by email finished on 7.09.05 or earlier, or under way
  when the deployment was upgraded, may not have reached these fields**: run it again (one under way reaches only the scopes not yet
  walked, and matches by `sub` only). Cost: three GetItems per scope on voc-radar. Not reached: a row whose
  `updated_by` is the username of an account deleted before an erasure reached it, a rerun after
  the deletion included (the saved `sub` still matches; the username is gone): rerun before the account is deleted, or
  find such a row by hand. A "Scan now" the person started that is still running (up to about 15 minutes) when the
  walk passes its scope is reached too: the walk takes them off the scan's lock, and the scan then writes its outcome
  without `requested_by` (see "A running Radar "Scan now"" below).
- **The agents' and workflows' attribution fields** (`person_fields.py`
  `agents_step`). Then, in the same scope, the walk pages its agents and workflows (voc-agents' listing index; archived
  ones too) and each one's own partition, and clears what names the person (an id REMOVEd; a name a view shows,
  `paused_by`, a LOG row's `username`, `updated_by_username`, `saved_by_username` and a decision's `by_username`, and
  a workflow's `archived_by` and a migration copy's `migration_paused.by`, set to "Team member", so the history never reads a revision as the built-in
  template's): an agent's `created_by`, `updated_by`,
  `paused_by`; its LOG rows' `by` and `username`; its runs' `requested_by` and a decision's `by_sub` / `by_username`; a
  workflow's `created_by`, `updated_by_username`, `archived_by`, `saved_by`, `saved_by_username`; its revisions'
  `saved_by` and `saved_by_username`. Each field is cleared in its own update, only while it still names the person (a
  run's `requested_by` by the person's `sub` alone). The job counts `agent_people_fields_cleared`. Run again every
  erasure by email finished or under way on 7.09.05 or earlier. An agent (`person_fields.py` `_turned_off`)
  whose owner is the person (`owner_sub` by their `sub`, or, on an agent with no `owner_sub`,
  `owner_username` by their username) is turned off in one update while it still names them: `enabled` and `paused`
  false, `owner_sub`, `owner_username`, `paused_at` and `paused_by` removed (an agent runs as its owner, and Run now
  still runs a paused agent). No LOG row is written. The job counts `agents_turned_off`, the agents that were on. A
  stale `owner_username` of the person beside another person's `owner_sub` is only removed (that agent runs as its
  owner). The administrator who turns such an agent on again becomes its owner, as an engineering agent takes the
  administrator who enables it; until then no run of it starts (Run now and a decided run's resume answer 409
  `OWNER_FIRST`, and every start takes the run lock only while the agent has an owner). A decided
  run's journal too (`RUN#{run}` / `EVT#…`, a workspace's `WS#{ws}#RUN#{run}`, the migration's copies among them): a
  run whose row carries a `decision` has its journal read, a page a step, for each event's keys, `kind` and `summary`
  only, and a `decision` line that begins with the person's username ("Closed by <username>: …", "<username>
  decided: …") names "Team member" there instead, the rest of the line kept, counted in `agent_people_fields_cleared`
  (matched by the username alone: the line holds no `sub`). Not reached: a run already under way when the erasure
  lands (a plain run's next steps act as no one; an engineering run keeps the person as its `actor` until it ends:
  the engineering runs' actors below), and a name another journal line quotes. Since 8.00.00 the projects walk also
  takes the erased address itself out of every run's journal (each event's `summary`, `[removed]` in its place, with
  or without an account; `lambda/jobs/retention/journal_text.py`, after each scope's comment series: one Query per page
  of agents, of each agent's runs and of each run's journal), counted in `free_text_redacted`. Cost: one paged Query of each agent's and workflow's partition per listed scope,
  billed on each row's whole size (a run's row carries its context), and of each decided run's journal.
- **Plan mode's approvers** (`lambda/jobs/retention/plan_approvers.py`). The deployment's erasure, for each of the
  person's subs: the plans listed by `PLANS#{sub}` on voc-agents' listing index, then (8.00.00) those they took off
  their list, listed by `PLANSHIDDEN#{sub}` (the Agents page's "Delete" moves a plan there), lose `approver_sub`,
  `approver_username` and that listing key in one update while `approver_sub` is still the sub, and their `hidden_by`
  in another while it is the sub (each plan counted once in `agent_people_fields_cleared`); the plan, its steps and
  its journal stay, off every list. An active plan stops at its next step (the conductor refuses a plan with no
  approver). Then (8.00.00) their cap row `PLANCAP#{sub}` (the sub in its key and a count of active plans) is
  tombstoned (`AUDIT#tombstone#agent_plan_caps`, the sub hashed) and deleted, counted in `plan_caps_deleted`: the
  person may approve again and starts at one, and a plan of theirs that ends meanwhile gives its slot back to no row
  and ends all the same. A workspace's own erasure (8.00.00) reaches that workspace's plans by its agents registry
  (`WS#{ws}#AGENT_REGISTRY`, each plan's `META` read only once it names the workspace), the same fields, and leaves the
  cap row (it counts every scope's plans). The deployment's erasure walks each listed workspace's registry the same
  way, which is how it reaches a plan keyed in that workspace's layer (8.00.00: `WS#{ws}#PLAN#{id}`, listed on
  `WS#{ws}#PLANS#{sub}`, not on `PLANS#{sub}`). Plans hidden before 8.00.00 have no listing key until
  `voc-datalake/scripts/workspaces/hidden_plans_listing_backfill.py --apply` has run. Each plan the walk reaches
  (8.00.00, G90, `lambda/jobs/retention/plan_text.py`): the person's own and every plan a workspace's registry lists,
  whoever approved it, loses the erased address itself (case-insensitive, `[removed]`, the words around it kept) from
  its goal, its approved document (`plan_json`: the goal and each step's title and arguments), its summary, its
  steps' titles, outputs and errors and its journal's lines, each field rewritten while it is still the value read;
  each row changed counted in `free_text_redacted`. A step's waiting or accepted write keeps its text (its approval
  is pinned to that write's fingerprint), as does the plan's own `fingerprint`. Instead (8.00.00, review
  retention-04 #2, `lambda/jobs/retention/plan_steps.py`), a step still waiting for its approver on a write (or a
  retry) that names the erased address is declined the way the approver's Decline does: the step fails with "Declined:
  the waiting write named a person whose data was erased.", the waiting write is removed, a `step_declined` journal
  event records it, and its dependents are skipped; the update holds only while the step still waits on that very
  write, so an approval that landed first stands. Each declined step is counted in `plan_steps_declined`. A write
  already approved and about to run (8.00.00, review retention-04 residual) is stopped by the conductor instead, just
  before it runs: each erasure by email without a source records its start, each later invocation's claim (`alive`)
  and its end under the address's hash (`AUDIT#erased_address#{sha256 of the address, trimmed and lower-cased}`,
  `lambda/shared/erased_addresses.py`; put only, never the address; the end is written first, before its audit row),
  and a run that never wrote its end (a killed invocation) counts until an hour after its last row (the worker's
  15-minute timeout, its 40-minute maximum event age and a margin: nothing of it deletes after that), and a write step whose step, approved write or earlier outputs name an address an
  erasure ran on since the plan was approved (a workspace's own erasure: in that workspace's plans only) fails with
  "Not run: the write named a person whose data was erased after the plan was approved." (no retry; its dependents
  are skipped); a record that cannot be read pauses the step on its retry (`lambda/agents/conductor/plan_erasure.py`;
  one strongly consistent Query per address in the write, never a Scan). Every plan of the deployment, whoever
  approved it, is reached too (8.00.00): a deployment plan is listed in the deployment's plans registry
  (`PLAN#deployment_registry`, put with the plan), which the deployment's erasure walks after the person's listings;
  plans approved before it are listed by voc-retention's layout backfill (step `deployment_plans`, started by the
  daily retention window until its mark is written), and until then one someone else approved keeps the address in
  its text. Cost: one paged Query of each reached plan's partition, one update per row that holds the address, and
  per declined step one update, the journal's counter update and one put; the registry: one keys-only Query a page
  of 100 plans. Not reached: a plan an admin took off someone else's list keeps that admin's `hidden_by` until the
  approver's own erasure.
- **The flag rows the person edited** (8.00.00, `lambda/jobs/retention/flag_editors.py`). An admin's write of another
  person's flags or way of working (`PUT /users/{username}/flags`) stamps that person's row (`USERFLAGS#{sub}` /
  `config` or `ai_mode`) with `updated_by`, the admin's sub, and puts the admin's editor row `USERFLAGS#{admin}` /
  `EDITED#{sub}#{row}` beside it. The deployment's erasure, for each of the person's subs, reads their editor rows a page
  of 100 at a time (a strongly consistent Query, keys only); each named row loses `updated_by` while it is still the
  sub (a row saved since by someone else keeps its new editor), counted in `flag_editors_cleared`, and the editor row is
  deleted. The flags themselves stay: they are the edited person's own (tenet 3). A workspace's own erasure does not
  walk them (a person's flags are the deployment's). Rows saved before 8.00.00 have no editor row until
  `voc-datalake/scripts/workspaces/flag_editors_backfill.py --apply` has run. Cost: one Query per sub and one
  UpdateItem and one DeleteItem per edited row.
- **The personas' copiers** (`person_walks.py`). In each scope the walk reaches (the
  deployment's and every listed workspace's, or a workspace's own job's), every persona of every project its registry
  lists (a deleted project's too) and of its persona library is read for its keys and `copied_from.copied_by` only, a
  page a step; a `copied_by` that is the person's `sub` is REMOVEd while it still is, the rest of `copied_from` kept
  (where and when the copy came from). The job counts `persona_copiers_cleared`. Run again every erasure by email
  finished or under way on 7.09.05 or earlier to reach these fields. Cost: one paged Query of each project's personas per
  scope.
- **The engineering runs' actors and objects** (with the engineering agents;
  `lambda/jobs/retention/engineering_actors.py`, after the plans, in the `board_ballots` phase). In the
  deployment's own erasure the engineering scope's runs (`default`, then the default workspace's id once the
  deployment has moved into it), then (8.00.00 per workspace) each listed workspace's own runs as the phase walks that
  workspace (`engineering_actors.py` `actor_scopes`; an address no account holds walks them alone, for the runs that
  cite its reviews); in a workspace's own erasure that workspace's runs only. They are found by the months' runs lists as the
  lineage pass finds them: each run's `META`
  is read for its `status`, `started_by`, `stop_requested_by` and `parent.by` (a child run's restarter), then, an ended
  run (`done`, `failed`, `stopped`), its `RUNLOG#`, `TASK…`, `STEP#`, `GO#`, `DIRECTION#v`, `CHILD#`, `REACTIONS_ASK`,
  (since 8.00.00) `REACTIONS#` and `MSG#` rows a page a step, for their keys and `actor`, `posted_by`, `updated_by`,
  `lease_agent`, `by`, `asked_by` and a conversation row's `message` only (never its records or spend rows), then
  (since 8.00.00) its `ACTOR#` and `NOTE#` rows. A run's history is written since 8.00.00 in its audit partition
  (`WS#<scope>#AUDIT#engineering#run#<run>`, `RUNLOG#` and `TASKLOG#` rows no role may change), and those rows name
  nobody: who made each change is an `ACTOR#<the history row's sort key>` row of the run's own partition, its `actor`
  the person's sub (or an agent's id, the supervisor's label), which the history row names by `actor_sk`. The walk
  rewrites that row like any other and never reads the audit partition, so the owner's option C holds for the history
  written since 8.00.00 too. What a person typed on a run's
  history (a signal's note, a caps raise's reason, a block's reason: a `NOTE#` row's `note` since 8.00.00, inline `note`
  or `reason` on a row of before; a go's `reason`) loses the erased address by the free-text rule (`[removed]`, the
  words around it kept), counted in `free_text_redacted`; so does a tenets decision's `reason`, on its version row
  (`TENETS#…`) and on a log row of before 8.00.00. Each of those values of the run's own partition that is one of the person's subs becomes the erased marker
  `erased:person` (`human:erased:person` where the board writes `human:<sub>`), in an update held to the value read, a
  child run's runs list row's `parent.by` with its META's; the statuses, times, order and every other actor stay: the
  run's history still says that a person started it, sent a signal, took a task, restarted or stopped it, and when,
  never who (D5's exception over D4's history for the person's id only). The marker is no person's subject (the
  broker's dial reads it as Human-driven, without a read). The job counts `engineering_actors_cleared`. A message in
  the run's conversation (`MSG#`, `lambda/jobs/retention/engineering_messages.py`) the person sent gets the marker as
  its sender's id, and the erased address in any message's summary becomes `[removed]` (the shared free-text rule:
  the rest of the words stay), counted in `free_text_redacted`; a reactions read the person asked for by hand
  (`REACTIONS#`) gets `human:erased:person` as its `asked_by`.
  **The run's objects.** An ended run that names the person, or whose `META` cites one of the reviews an erasure of
  the same address deleted (`engineering_citations.py`), is reached: before any of its values is cleared, every
  version of its objects in the engineering workspace bucket (voc-eng-workspace) is deleted
  (`engineering_objects.py`): everything under `ws/<scope>/runs/<run>/` but its `_manifest/`, everything under
  `ws/<scope>/reports/<run>/`, and each ended child run's `_seed/`. Counted in `engineering_objects_erased`; a child
  still under way keeps its seeds, and its parent is then counted under way.
  **The knowledge packs** (8.00.00, `lambda/jobs/retention/engineering_knowledge.py`, after the runs in each scope the
  runs are walked in): every connection the scope's `CONNECTIONS#<scope>` partition in voc-agents lists (a removed one
  too: its row stays), read for its keys alone, then its partition in voc-engineering (`WS#<scope>#REPO#<connection>`) a
  page a step, for the keys, the attributes that name a person and a rejection's reason only. A knowledge pack's version
  row keeps its author (an administrator's edit), approver and rejecter (`author`, `approved_by`, `rejected_by`) and its
  log rows who approved or rejected it (`by`); beside them the tenets' rows who decided or accepted a version
  (`decided_by`, `accepted_by`, `by`) and the agent docs' rendering rows who approved it (`approved_by`). Each of those
  values that is one of the person's subs becomes `erased:person` in place, in an update held to the value read, as the
  runs' actors walk writes it; counted in `engineering_actors_cleared`. A rejection's typed reason (the version row's
  `rejected_reason`, its `KPACKLOG#…#rejected` row's `reason`) loses the erased address itself, the literal,
  case-insensitive, becoming `[removed]` while the words around it stay, in an update held to the text read; counted in
  `free_text_redacted`. The owner's decision (2026-12-27): no new pack version is published and no object is written:
  the pack's JSON in voc-eng-workspace (`…/pack.json`, written once, D1) keeps the sub of a claim a person edited (its
  `author`), and the person's account is removed by the erasure of the accounts (G120), so that sub names no one the
  deployment can still reach. Every status, time, digest and sort key stays. The grants: `RetentionKnowledgePolicy`
  (`lib/stacks/retention-engineering-knowledge.ts`), a policy of its own attached to the retention role alone. Cost: per
  scope one Query of its connections per 100, and per connection one Query per 100 rows of its partition, billed on each
  row's whole size, plus one UpdateItem per value changed. Not reached, named: the learn records built from manifests
  hold no sub, so they are left; and a run started before the runs list existed (7.47.00 to 7.50.00) has no list row and
  is not reached, but those builds were pre-release and never published, so no public deployment has such a run.
  **The skills' notes and the administrators' names** (8.00.00, stream R3D, `lambda/jobs/retention/engineering_notes.py`,
  after the knowledge packs in each scope). What an administrator typed on a skill's decision is a note row of the
  scope's skill partition in voc-engineering (`WS#<scope>#SKILL#<connection>#<role>` / `NOTE#LOG#…`, `note`), beside
  the decision's log row in its audit partition, which no role may change; a log row of before 8.00.00 is in the skill
  partition itself, its `comment` inline and who by `by` (a sub). For the shared skill and every listed connection, each
  of the 14 agent roles' partitions is read a page a step, its `LOG#` to `NOTE#` rows only, for those fields: a `note` or
  old `comment` holding the erased address loses it (`[removed]`, counted in `free_text_redacted`), an old `by` that is
  the person's sub becomes `erased:person` (counted in `engineering_actors_cleared`). The administrators' rows of
  voc-agents are read whole, in each scope (the deployment's partitions, or a workspace's `WS#<ws>#…`): the setup
  guide's (`SETTINGS#engineering_setup`), the engineering settings' (`SETTINGS#engineering`: the hard cap, the roles'
  models, the Fable switch, the Kiro key, and their history of before 8.00.00), the repository connections'
  (`CONNECTIONS#<scope>`: each connection, its GitHub Apps, a change's typed reason on its note row, `NOTE#…`, and the
  audit rows of before 8.00.00) and each listed connection's CI attestations (`CONNECTIONS#<scope>#CI#<connection>`).
  Who made a change (`by`, `by_name`, `created_by`, `updated_by`, `removed_by`, `stored_by`, a fork's `owner_name`, a
  fine-grained token's `token_owner_name`, a role's model's `by:<role>`: a username or a sub) becomes `erased:person`
  when it is the person's; a `reason` or `note` loses the erased address. Each change is one update held to the value
  read; nothing else moves. The settings' and the connections' partitions are denied to every writer but the Agents API
  (`lib/stacks/engineering-runtime-grants.ts` `denyHardCapWrites`); the retention worker holds its own copy of that
  Deny with one exception, an UpdateItem of exactly those attributes (`hardCapDenyStatementsButNames`), none of which
  decides anything: it still cannot put, delete or batch-write there, turn the cap off, change a model, a switch, the
  key or its listing lock, a connection's repository, credential or version, or an attestation's state (pinned by
  `lib/stacks/retention-policy-evaluation.test.ts`). Cost: per scope a Query per page of the setup guide's, the
  settings' and the connections' partitions (the last grows by one note row per change given a reason, read 100 a step), one Query
  per 100 connections, and 15 Queries (most empty) per connection (14 roles and its attestations) and 14 for the shared
  skill, plus one UpdateItem per value changed. **Not reached, named**: a Kiro key's listing lock of before 8.00.00
  keeps who asked by name in its `listing` map (`SETTINGS#engineering` / `KIRO_MODELS`) until the next listing
  replaces the row; the map is the lock, so the erasure does not write it. Since 8.00.00 the lock names who asked by sub.
  A run still under way is left as it is, every row of it, and counted in `engineering_runs_under_way` when it
  names the person (the runtime still reads its starter and its Stop's asker): its META and walked rows
  are read, never written, until one names them, so another person's live run is not counted. Since 8.00.00 each
  scope's walk ends with a late pass (`lambda/jobs/retention/engineering_late.py`): it reads again, the same way, each
  run under way it read clean (on which the person may since have acted on rows the walk had passed) and every run
  started since the walk began there (one the person started after the walk had listed its month), and counts each
  that names the person under way (one run counts once). More than 100 runs under way read clean in one scope count
  as one more run under way, so the job asks for a rerun rather than leave them unread. How long a run stays under way has no bound of its own: it waits at a
  person's decision point (a spent budget, a coordinator that did not launch, a failed checkout, a flow step) until
  someone decides, and 30 days after its start it is held at the `thirty_days` point, which only a Stop ends. While
  `engineering_runs_under_way` is above 0 the erasure is not complete for that person: the job's row says
  `engineering_runs_complete: false` (a flag of its own), the erasure panel asks for those runs to be stopped or
  finished and the erasure submitted again, and the job's details show the count. Stop or let those runs end (the run
  monitor's Stop ends a run at any decision point), then run the erasure again; its row then says
  `engineering_runs_complete: true`. Cost: per listed run, one
  Query of its `META` and at least one of each of the nine prefixes, billed on each row's whole size; the late pass
  adds the same per run it reads again and one runs list Query per month since the walk began.
- **A running Radar "Scan now"** (8.00.00): the scan names its requester on the scope's `RADARSCAN` / `LOCK` row while
  it runs; the erasure removes them from the lock before `LAST`, and the scan writes `LAST` with its requester only in
  one transaction that checks the lock still names them (`lambda/jobs/radar_scan/handler.py` `_put_last`), so a scan
  that ends after the erasure passed never writes the person back. A plain agent run under way writes no person back:
  its `RUN#` row is put once at its start (the erasure REMOVEs its `requested_by`, and later writes update other
  fields), and its notices go only to the subs its rows still name.
- **The email inbox's sender rows** (`lambda/jobs/retention/email_senders.py`, the `email_senders`
  phase, after the participants). The inbox counts each authenticated sender per UTC day in voc-watermarks, keyed on a
  hash of the address (docs/email-intake.md#erasure-of-the-state-rows). An erasure by email without a source reads the
  address as the intake reads a `From` header (`parseaddr`, trimmed, lower-cased; a value with no `@`, or naming a
  `domain:` bucket, reaches nothing) and deletes its counter rows of today and the 5 days before by their exact keys (no
  GetItem, Query or Scan; each DeleteItem returns the deleted row only to count it), in the deployment's scope and every
  listed workspace's (the migrating default's copies among them), a workspace's own erasure in its own, and in a
  workspace its directory rows in voc-aggregates of today and the 8 days before (put again at every count, a directory
  row can outlive its counter row's window). The job counts `email_sender_rows_deleted` (the rows that
  existed); no tombstone (a counter is no item; its only name is the hash). A row DynamoDB's TTL sweep has not removed
  past its window (no documented bound) stays until it does. Left to their `ttl`: the forward, subject, thread and
  message rows and the `domain:` buckets (no address leads to them). Since 8.00.00 the step also reads the address's
  copies rows and deletes the inbox's originals and unnamed raw copies they name, each with a tombstone, and an
  erasure by email limited to `email_intake` walks it too; a deleted email item takes its original and its content row
  with it ([email-intake.md](email-intake.md#erasure-of-the-copies), `email_copies_deleted`,
  `email_content_rows_deleted`). Without `EMAIL_SENDERS_TABLE` the phase does not apply. Cost: at most 24 DeleteItems per scope (six counter rows; in a workspace, nine directory rows in the senders'
  own listing, `WS#{ws}#EMAIL_SENDER_KEYS` since 8.00.00, and the same nine in `WS#{ws}#WATERMARK_KEYS`, where rows
  of before the upgrade stay until their `ttl`).
- **S3 import originals.** The `s3_import` plugin keeps each imported file as uploaded under
  `raw/s3_import/…` (`ws/{ws}/raw/s3_import/…` for a run in a workspace) when its profile keeps whole files.
  Since 8.00.00 each row's item names the file (`import_file_uri`) and the import-history run that read it
  (`import_run_id`). An erasure (by email, author, …) that deletes an S3 import's item (its `source_platform` is
  `S3 - <folder>`) rewrites that one file without the erased records, the deployment's and a
  workspace's alike (a workspace's through the rewrite role: [Whole-file archives](#whole-files)); one it cannot rewrite
  (an XLSX, one over 64 MB, no record holding the value) and every whole-source erasure's are kept and listed in
  `files_needing_review`. An item stored before 8.00.00 names none, and its erasure lists that scope's originals folder
  (the `s3_import` folder under `raw/` or `ws/{ws}/raw/`) when it holds any file (listed once per folder and
  invocation, paging past delete markers): an admin removes the person's rows by hand, as for a kept whole-file upload. A retention window never meets one: an import's
  `S3 - <folder>` is no profile id, and a profile with a window keeps no originals.
- **Voice sessions' scratch** (with the voice personas, on by default; `-c voicePersonas=false` leaves them out;
  `lambda/jobs/retention/voice_scratch.py`, [voice-personas.md](voice-personas.md)). A voice session's start writes
  the persona's evidence pack (up to 20 reviews, each its stored text) under `scratch/voice/<session>/` (a
  workspace's `ws/<ws>/scratch/voice/<session>/`), with the transcript parts beside it; both expire after 2 days.
  The lineage passes list each scope's scratch, read each session's `evidence.json` only, and delete every version
  under a session whose evidence cites a review the run erased (`voice_sessions_erased`); a session that cites none
  is left. Evidence that cannot be read fails the job, named (`VoiceEvidenceUnreadable`).
- **Morning briefs** (8.00.00, `lambda/jobs/retention/briefs.py`, [briefing.md](briefing.md#erasure)). A trending
  card stores review quotes and every card its review ids, and the model's words around them may reword or translate
  a quote; brief rows have no `ttl`. Each brief row is indexed by the reviews it cites (`BRIEFCITE`, a workspace's
  `WS#{ws}#BRIEFCITE`). For each review it deletes, before the review goes, the item deleter marks it erased in its
  scope's index, Queries that index for it (never a Scan) and, in each brief row named, takes the quote and the id
  out and clears every word the model wrote back to the code's titles (ideas and personal notes dropped, the headline
  and summary emptied); the row and its citing cards get `erased_evidence`, the row is rebuilt by the next build from
  what is left, never deleted; then the review's index rows go. Each changed row counts in `briefs_redacted`. A build
  that read the review before the erasure and writes after it takes the review out of its own row (it reads the
  erasure's mark). A row rebuilt meanwhile is read again, three times at most (`BriefKeptChanging`). Briefs written
  before 8.00.00 are indexed by the `brief_citations` phase, first in every run of the deployment's scope and started
  by the daily window, with no operator step.

- **The person's own conversations and personal memories** (8.00.00, an erasure by email without a source,
  `lambda/jobs/retention/person_own_data.py`). The address is resolved in the user pool as for the ballots (one
  `AdminGetUser`, then lower-cased): only an account whose email equals the address (case aside) and is VERIFIED, one
  at most, is taken; a partial or unverified match erases nothing. In every scope the job walks (the deployment's
  erasure: the deployment's and every workspace the platform lists; a workspace's own erasure: that workspace only,
  D8) the person's conversations (`USER#{sub}`, `WS#{ws}#USER#{sub}`, with their row in the workspace's
  `CONVERSANTS` list) and their personal memories (`MEM#user#{sub}`, `WS#{ws}#MEM#user#{sub}`) are deleted, each row a
  tombstone first (`AUDIT#tombstone#conversations` / `AUDIT#tombstone#memory`, the job's legal basis, the sha256 of
  the sub, never the sub), counted `person_conversations_erased` and `person_memories_erased` on the job and its
  audit row. Their rows in the citation index below go with them (unlinked: no pointer to their sub is kept).

- **Other people's conversations and memories that cite or quote the review** (8.00.00, every erasure and retention
  window, `lambda/jobs/retention/review_reach.py`, `lambda/shared/review_copies.py`). Never deleted: they are their
  owners'. Each review the job deletes (a feedback item or a Radar review) is looked up, in its own scope only, in a
  citation index (`lambda/shared/review_citations.py`, voc-aggregates: `CONVCITE` and `MEMCITE`, a workspace's
  `WS#{ws}#CONVCITE` and `WS#{ws}#MEMCITE`; one Query a family per review, never a Scan). Before that, the review is
  marked erased there, with the hashed runs of its words (never the words), so a conversation or memory indexed later
  meets the mark and takes the review out itself. In every conversation and memory found:
  - a conversation (its messages, title and page): the review's record in a tool result becomes `{"erased": true}`
    (its text, and the model's summary of it, with it), its id leaves a list of ids, a `[fb:<id>]` citation and every
    quote of its words (six words in a row, or the whole of a shorter text, whatever the case and spacing) become
    `[removed: erased review]`; the conversation is kept and marked `erased_evidence` (`count`, `job_id`, `mode`,
    `at`), counted `conversations_redacted`. Its `revision` is kept, so the stream's or the browser's next save is not
    refused; if that client still held the review, the save is indexed again and meets the mark;
  - a memory learned from what cited the review: its statement loses the quotes and citations, and then its
    embedding (made from the old words), which (8.00.00) the memory extractor makes again from the new statement once
    the erasure has queued it (`lambda/shared/memory_reembed.py`: the worker's one SQS grant, SendMessage to the
    memory-extract queue), so it is retrieved again; marked `erased_evidence` in any case, counted
    `memories_redacted`.
  The index is kept by its writers and by voc-retention itself, with no operator step: the memory extractor indexes
  each memory it writes or reinforces by the reviews its source cites (a session's messages and tool results, an agent
  run's journal), a merge by its memories'; the `review_citations` phase (`lambda/jobs/retention/review_backfill.py`),
  in every run of the deployment's scope and started daily by the retention window, Queries the conversations' kind
  index for every conversation saved since its last pass (the first pass: all of them), and indexes once the memories
  written before 8.00.00 (each scope's status index, a memory's sources read back) and stamps the chat-page records
  saved before 8.00.00 with their `kind` (a keys-only Scan, once; the chat API stores the kind since), so they join
  the index. The same phase gives each assistant conversation saved before 8.00.00 its `scope_kind` (one conditional
  UpdateItem of that attribute alone, from its partition: `lambda/jobs/retention/scope_kinds.py`), the leadership
  view's per-scope index key ([leadership-view.md](leadership-view.md)); it reads no message and writes nothing else. A deployment's erasure reaches every workspace's copies (each in its own workspace's index, as it deletes
  that workspace's items); a workspace's own erasure, its own alone (D8). A workspace's own erasure (8.00.00) runs
  the `review_citations` phase first in its own scope only: its list of conversation owners (`WS#{ws}#CONVERSANTS`),
  then each owner's conversations there saved since the deployment's last pass began, and (until the deployment's
  memory walk has ended) its own memories, each indexed before anything is deleted; it never reads the kind index,
  which spans every scope. So a conversation saved since the last pass is reached by the erasure itself.

### Delete all data from a source

Removes a whole dataset in one job: a mis-imported CSV, a demo or test source, a Web Reviews page
you no longer track.

> **The source keeps running.** Deleting its data does not turn it off. If its schedule or plugin is
> enabled, new reviews keep arriving during and after the job: **disable the source first** (Data
> sources page) if it should stay empty. The dialog says so, and shows a warning when the source's own
> schedule is on (from the `GET /sources/status` read the Sources page already makes; a source with no
> schedule of its own, such as one Web Reviews page or a feedback form, gets the plain note only).
> The CSV and JSON files uploaded to the source (`raw/csv_upload/…`, `raw/json_upload/…`) are
> **deleted** with its reviews: every row of such a file is filed under the source its upload named, and since
> 8.00.00 so is an upload of the source no review points at (its metadata names the source).

The request is `POST /settings/erasure` with
`{field: 'source', value: '<source id>', confirm: '<source id>', legal_basis: '<why>'}`:

- `confirm` must repeat the source id exactly (a server-side type-to-confirm; the Settings dialog
  sends what the person typed). Otherwise **400**.
- The source must be known: a configured source profile, or a source the aggregator has counted
  (a `METRIC#daily_source#<id>` row). That includes sources without a profile, such as each Web
  Reviews page (`web_<site>_<app>`). Otherwise **400** `Unknown source`. `GET /settings/erasure`
  answers `{jobs, sources}`, where `sources` is that list. The counted sources are read keys only and
  deduped while paging, and kept for 60 seconds in a warm container, so a just-counted source can take
  up to a minute to appear.
- **409** while another erasure job of the same source is queued or running. A live job whose row
  has not moved for an hour (`progress_at`, else `created_at`) is treated as dead and does not block;
  so is a live row with neither timestamp readable (logged), so a malformed row cannot block the
  source forever.
  Two starts in the same instant cannot both pass: the start also takes the source's lock row in
  `voc-aggregates` (`pk JOB#erasure`, `sk SRCLOCK#<source>`, `job_id`, `locked_at`) with a conditional
  write that succeeds only when there is no lock, it was released, or it was taken more than an hour
  ago. The loser answers **409**. The worker releases the lock when the job completes or fails, by
  setting `released_at` (an UpdateItem that names the job, so a job whose stale lock was taken over
  never frees its successor's; on `voc-aggregates`, `voc-retention` may delete only in the test responses'
  own partitions, `FEEDBACK_FORM_TEST`, never a lock, job, audit row or anything of a form's own). A start whose
  worker invoke fails releases it at once. Each hand-over keeps it and renews `locked_at`, so a job
  that runs for hours never presents a stale lock. Renewing and releasing are best effort: a failure
  is logged, never fails the run, and an unreleased lock goes stale after an hour.
- The job row keeps `field: 'source'`, `source` and the usual `value_hash` (the SHA-256 of the
  source id, for one audit shape across modes).

What the worker does:

0. **Check.** The job row must name the invoked source (`source` = the invoke `value`) and that id
   must match the source-id pattern the route checks (`SOURCE_ID_RE`). Otherwise the job fails with
   `Run failed (ValueError)` before anything is deleted (defence in depth for a job row written some
   other way).
1. **Reviews.** It scans `voc-feedback` with a `source_platform = <source>` filter, writing each
   page's tombstones, then deleting each item with its own per-item archive and the whole-file upload
   it came from (every version). It does not Query `pk = SOURCE#<source>`: an item stored before
   8.00.00 is in its brand's partition (`SOURCE#<brand_name>`) until the feedback re-key copies it, and
   both copies are erased ([Data lake structure → The feedback key](data-lake-structure.md#the-feedback-key-and-its-re-key-80000)).
   Only the attribute tells sources apart everywhere.
2. **Radar reviews.** The same scan over `voc-radar`, for a source that sends its reviews to Radar.
   For `feedback_form`, the deployment's forms' test responses (`FEEDBACK_FORM_TEST`) go first (see "A feedback form's test responses" above).
3. **Raw files.** It then deletes every object version and delete marker under `raw/<source>/` and
   `silver/<source>/`, 1,000 at a time, including archives no item points at any more. The prefix ends in `/`, so
   erasing source `web` never reaches the folder of a source named `web_shop`. (A workspace's own job sweeps
   `ws/<ws>/raw/<source>/` and `ws/<ws>/silver/<source>/`; its `ws/<ws>/raw/s3_import/` is listed for review, never
   deleted.) Since 8.00.00 the `orphan_uploads` phase then walks the scope's `csv_upload/` and `json_upload/` folders
   (`lambda/jobs/retention/orphan_uploads.py`, one listing page and each current file's head a step) and deletes
   every version of each upload whose S3 metadata names the source, no item pointing at it (all its rows refused,
   its links expired, a confirm sent twice, a workspace's upload of before 7.109.00), with its copy in a migrating
   default; a JSON upload whose head names no source (one of before 8.00.00) is judged by the source the one-off
   sweep `scripts/retention/attribute_json_uploads.py` recorded for it (`UPLOAD_SOURCE` / its key in voc-aggregates:
   its import run's `source_id`, else the one source of the items pointing at it; dry run by default, `--apply` to
   write the records, never a delete), and listed for review when it has no record; another source's is left. The archives named before 3.06.00 (a sanitised or truncated id) are under `raw/<source>/` and go with this
   sweep too.
4. **Lineage.** It marks the personas and documents that cited a deleted review (see above).
5. **Progress.** While it runs, the job row carries `deleted_items`, `deleted_objects`,
   `deleted_radar_items`, `artifacts_marked`, `phase` (`registries`, `items`, `form_tests`, `radar`, `raw`,
   `orphan_uploads`, `exports`, then the lineage phases) and
   `progress_at`, refreshed when the counts move and at least every
   minute. `deleted_objects` counts files: the per-item archives, the uploaded files, plus each key
   under the folder that still held a version (a delete marker alone is not counted). It hands over
   to a fresh invocation before its timeout, in any phase, and every hand-over moves `progress_at`
   (8.00.00). The worker drops an invoke older than 40 minutes (its `maxEventAge`), so a job whose row
   has not moved for an hour stopped: the panel shows it failed ("The erasure stopped before it
   finished", or "did not start" for one never claimed), a late hand-over that still finds it so runs
   nothing and ends it failed (`JobStalled`), and starting the erasure again continues it.
6. **Metrics.** Each DeleteItem reaches the aggregator as a stream REMOVE, which decrements every
   counter the insert added (pinned by `TestADeleteReversesExactlyWhatTheInsertAdded` in
   `lambda/aggregator/test/test_handler.py`). Dashboard counts fall while the job runs, and an open
   Administration page refreshes the app's feedback views when it sees a job it showed running end.
   The `METRIC#daily_source#<id>` rows stay at 0, so the source stays in the picker.

What it keeps:

| Kept | Why |
|---|---|
| A JSON upload of before 8.00.00 that no remaining item points at, whose head names no source and which the one-off `scripts/retention/attribute_json_uploads.py` recorded no source for | The `orphan_uploads` phase deletes every other upload of the source no item points at (its S3 metadata, or that sweep's record, names the source); this one cannot be told to be the source's, so it is listed for review in the job's `files_needing_review`. Run that sweep (`--apply`) and erase the source again rather than delete a file by hand (a delete outside `voc-retention` leaves no tombstone, D5) |
| The source profile, plugin settings, schedule and credentials | Deleting data is not removing the source. New reviews keep arriving until you disable the source (Data sources page) or remove its profile |
| The source's watermark (`voc-watermarks`) | Kept on purpose: the next scheduled run continues from where it stopped and does not import the deleted history again. To re-import it, delete the source's `voc-watermarks` row by hand (admin role) |
| Radar daily counters of the source's brand | Counts only, no content; Radar reads its love / hate themes from the reviews, which are gone. `scripts/retention/rebuild_radar_counters.py` brings the counts down to the reviews left |
| Logs, run records and circuit-breaker rows of the source | Operational rows, not customer feedback |
| The tombstones and the audit row | The record of the deletion (no content) |

### Deleting a whole workspace

A workspace's hard delete ([Multi-workspace](multi-workspace.md#export-and-delete), steps 3 and 4; on by default,
`-c workspaceHardDelete=false` turns it off, and then the request answers 403) is the data controller's own
request, not an erasure: a workspace admin types its slug and states the basis, which is
checked like an erasure's `legal_basis` (no email, phone number or similar: it is kept for good). It is the one
other job that deletes feedback and raw items (`voc-workspace-delete`, `lambda/jobs/workspace_delete/`), and only
that workspace's:

- **It and an erasure never run together in one workspace.** The request is refused (409) while the workspace's own
  export or erasure runs, or while a deployment erasure holds the workspace's exports; it takes the workspace's
  export and erasure locks, and once the workspace reads `deleting` the erasure routes answer its one 404. The
  default workspace the deployment moved into cannot be deleted until the move's cleanup (409).
- **The same tombstones.** Each item gets `AUDIT#tombstone#<source>` / `<ws>#<feedback_id>` before it is deleted,
  the key an erasure writes for the same item: a tombstone already there (an erasure's) is kept as it was. Each memory
  gets `AUDIT#tombstone#memory` / `<ws>#<memory_id>` (an erasure by email deletes the person's own personal memories under
  its own key, the sha256 of their sub then the row's sort key: `lambda/jobs/retention/person_own_data.py`). None holds content,
  a member's sub, a session or a conversation id; the job's `mode` is `workspace_delete`, with the request's basis
  and `kind` `request`: the processor writes none of its items back.
- **What it removes:** every row of the workspace it can list without a Scan (the registry `SWEEPS`,
  `lambda/jobs/workspace_delete/sweeps.py`: its credentials parameters, feedback, counters, run, failure, breaker and
  log rows, config lists and history, prototype pins, forms, import runs, erasure, reprocess and export jobs,
  watermarks, memory, Radar rows, board rows, settings, review links, projects, participants and lists, the Documents
  Library, plans, agents and workflows, the engineering scope's rows when it is that scope, its members'
  conversations, and its control-plane rows), and every version of every object under `ws/<ws>/` in the raw bucket
  and the S3 import bucket (raw, Silver, exports, imports' originals included).
- **What stays:** the workspace's audit trail (`AUDIT#WS#<ws>`, and the changes of its default PII policy,
  `WS#<ws>#AUDIT#source_default`), the tombstones, the platform's
  `AUDIT#workspace-deletes` rows (who, when, the basis, counts), the job row, and the slug guard (marked deleted, so the
  slug is never reused); the processing claims in `voc-idempotency` until their TTL, and backups and logs until they
  expire (TENETS.md D5's gaps). A cancel during its 21-minute fence brings the workspace back; the messages that arrived
  meanwhile were held, not dropped, and are replayed to the processing queue (8.00.00; docs/multi-workspace.md, "Export
  and delete"). Only a message the processor could not hold (one too large, or with the hard delete off) is lost.

### What erasure does not reach

Retention and erasure delete **feedback items, Radar reviews, their own per-item raw
archives and the items' kept Silver versions**, a feedback form's matching test responses, the whole-file uploads of an erased source, the voice sessions' scratch that cites an erased review, the engineering runs' objects that name or cite the person, the erased quotes and ids and every model-written word of the morning briefs that cite them, the erased review's records, quotes and citations in other people's assistant conversations and memories (above), an erasure by email the person's own conversations and personal memories, and the erased ids from the lineage lists of
workspace artifacts. Copies derived from a review before it was erased stay where they are:

| Copy | Where | What to do |
|---|---|---|
| Problem summaries and quotes inside generated persona, PRD, PR/FAQ and research documents | `voc-projects` (and its document versions) | The artifact carries `erased_evidence` once a cited review is erased. Open the project, find the person's words, edit or regenerate the document (regeneration reads the current feedback, which no longer has the item) |
| A sentence of another person's assistant answer or memory that rewords or translates the review without six of its words in a row (its record, quotes and citations are removed, above) | `voc-conversations`, `voc-memory` | The conversation or memory carries `erased_evidence`. Its owner reads it and edits or deletes it (`DELETE /chat/conversations/{id}`, Memory page → edit or forget); an admin can ask them to |
| A memory someone typed or imported themselves (`user_explicit`, an import's document) that quotes the review | `voc-memory` | Their own words, not derived from the lake: not indexed by review. An admin who knows of one asks its owner to edit or forget it |
| Idempotency rows of the processor | `voc-idempotency` | Keyed by a hash of the message, they may cache the processor's response for up to an hour, then expire through the table's TTL (`expiration`); wait an hour, or delete the row by hand |
| Whole-file CSV / JSON uploads that also hold rows that were not erased, which the erasure could not rewrite (since 8.00.00 it rewrites the rest: [Whole-file archives](#whole-files)) | `raw/csv_upload/…`, `raw/json_upload/…` in the raw bucket | Listed on the job as `files_needing_review` (Administration shows the keys). Remove the person's rows by hand (download, edit, delete every version with an admin role, re-upload if needed), or avoid it by giving the source a retention period or a non-`allow` policy |
| An S3 import's original file the erasure could not rewrite (since 8.00.00 it rewrites the rest, a workspace's too: [Whole-file archives](#whole-files)) | `raw/s3_import/…`, a workspace's `ws/<ws>/raw/s3_import/…` | Since 8.00.00 each item names its file (`import_file_uri`): the job lists that file as `files_needing_review` when it deleted an import's item and could not rewrite the file (an XLSX, over 64 MB, no record holding the value); for an item stored before, the folder when it holds a file. Find the file by its `original-key` S3 metadata, remove the person's rows by hand (every version, admin role) |
| A project's product documents (uploads and their extracted text, a PDF, DOCX or PPTX under `source/`, and a link's or an interview's text under `extracted/`) | a workspace's `ws/<ws>/projects/<id>/product_docs/`; the deployment's `projects/<id>/product_docs/` | An erasure by email without a source lists the documents whose filename or text holds the address as `files_needing_review`, and those it cannot judge as `files_not_checked` (in each workspace: images, other kinds, unreadable text; in the deployment's projects, judged by their extracted text of any kind, a document with none; both in the job view and Administration's erasure panel too). Look through each and delete a document that names the person from its project. A workspace's exports are deleted when any of its documents holds the address or cannot be judged |
| A reviewer's comments, a review link's audience, a project's owner and member addresses in the deployment's own projects, for an erasure by email that finished on 7.09.05 or earlier | `voc-projects` (`DCOMMENTS#…`, `DOCSHARE#…`, a project's `META`) | Reached now: run such an erasure again (the job kept only the address's hash) |
| Archives named before 3.06.00 for ids that were not filename-safe | `raw/<source>/…` | An erasure of the item lists the key for review (it is not named after the item's stem); a whole-source erasure of the source deletes it with the rest of `raw/<source>/`. See the archive naming note above |
| The person's account in the user pool (email, name) | Cognito, the deployment's directory (not the lake) | Delete the user (`DELETE /users/{username}`, Administration → Privacy & access → Users → the person's editor → Delete), which also removes their workspace memberships; while the account exists, a workspace's members list shows its email from Cognito |
| A value a hand edit removed from an item's text | `silver/<source>/<feedback_id>/` | An edit changes the enrichment and the text, never a person field, so no erasure looks in that item's history (since 8.00.00 one by `author`, email or CSV row does reach a version whose item a CSV correction moved on: `silver_versions_erased`). Erase the value before editing it out, or delete every version under that item's folder with an admin role |
| A workspace's engineering data for a workspace the listing no longer names | `voc-engineering` / `voc-agents` / voc-eng-workspace under `WS#<ws>#…`, `ISSUE_RUN#<ws>`, `ws/<ws>/…` | The deployment's erasure walks every workspace the platform lists (8.00.00 per workspace, `lambda/jobs/retention/engineering_scopes.py`); a deleted workspace's engineering rows go with its hard delete. The walk pages the listing by workspace id (8.00.00 W7b: `gsi1-listing-by-id`), so a rename while it runs moves no workspace out of its reach |

**The corpus ids on generated artefacts.** A persona, research report, PRD, PR/FAQ or
merged document stores `input_feedback_ids`, the ids of the reviews its prompts held
([project workspace](project-workspace.md#which-feedback-a-generation-reads)), and a persona its
cited `evidence_feedback_ids`. Only ids are stored, never review text. After a run deletes items,
the worker removes their ids from these lists and marks the artefact with `erased_evidence`
(above), so lineage never points at a deleted review.

Record what you removed by hand next to the erasure job: the job row keeps only the value's
hash and the legal basis, so it is safe to reference.

Least-privilege grants (`lib/stacks/retention-worker.ts`, pinned by `processing-stack-retention.test.ts`). Every
delete and audit put is in the role's inline policy. The reads and updates that delete nothing are in managed
policies attached to this role alone, each named an audit writer of the role's own audit partitions where it writes
their table (`lib/utils/audit-row-guard.ts`): `RetentionWalksPolicy` (the projects table's grants, the product
documents' and the Documents Library's text reads, the participants' reads); `RetentionReadsPolicy` (the feedback
boards' `Scan`, `GetItem`, `Query` and `UpdateItem`, the memberships' `Scan`, de-identifying `UpdateItem` and listing
`Query`, the participants' `UpdateItem`, a workspace erasure's filtered keys-only Queries of the feedback indexes and
its read of a workspace's `created_at`, a workspace's Radar reviews and version bump, the user pool read);
`RetentionMigrationPolicy` (the reads of the move into default, the default workspace's saved review links, a
workspace's status, a workspace's board listing); `RetentionPeopleFieldsPolicy` (the Radar, agents' and personas'
person fields); `RetentionListingsPolicy` (the S3 listings); and, with the engineering agents,
`RetentionEngineeringPolicy`.

The table below gives each resource's grants by family; the exact statements are pinned by
`processing-stack-retention.test.ts`. Since 8.00.00 the role also holds, beside the rows below: the `DeleteItem` of the
erased person's own conversations and personal memories (voc-conversations `USER#*`, one workspace id's
`WS#<ws>#USER#*` and `WS#<ws>#CONVERSANTS`; voc-memory `MEM#user#*` and a workspace's copy, `dynamodb:LeadingKeys`)
with their keyed Queries, and the reads and updates of the conversations and memories citing an erased review
(`lib/stacks/retention-person-data.ts`, `retention-review-copies.ts`); the Silver history's `GetObject`
(`ReadSilverHistory`) and write-once `PutObject` on `silver/*` and one workspace id's `ws/<ws>/silver/*`, with
Comprehend `DetectPiiEntities` and the enrichment surface's pinned Haiku line for its redaction
(`retention-silver-pii.ts`); the whole-file folders' `GetObject` and write-once `PutObject` (an erasure rewrites a file
without the erased records, `retention-whole-files.ts`); and the quarantine's listing, reads and deletes
(`quarantine/*`, `ws/<ws>/quarantine/*`, `retention-quarantine.ts`).

| Resource | Allowed actions |
|---|---|
| Feedback table | `GetItem`, `Query`, `Scan`, `DeleteItem`, on the table only, in the role's own policy. In `RetentionReadsPolicy`, `Query` of `gsi1-by-date`'s `WS#ws_<26 ?>#DATE#*` partitions for `pk`, `sk`, `gsi1pk` and `gsi1sk`, and of `gsi4-by-feedback-id`'s `WS#ws_<26 ?>#FEEDBACK#*` partitions for `pk`, `sk` and `gsi4pk`, each beside the erasure filter's attributes (`author`, `csv_row_id`, `metadata`, `source_id`, `source_platform`, `FEEDBACK_ERASE_FILTER_ATTRIBUTES`), `SPECIFIC_ATTRIBUTES` required (both indexes project every attribute): a workspace's erasure finds its items there and reads each again from the table (the `GetItem` above) before it acts. Why the filter's attributes are in the grant: IAM's `dynamodb:Attributes` may count the names a `FilterExpression` uses, so they are allowed so the filtered Query is never refused. They add no reach: the role's inline `GetItem` already reads whole rows of the table; `SPECIFIC_ATTRIBUTES` stays required (`ALL_ATTRIBUTES` and `ALL_PROJECTED_ATTRIBUTES` refused) and the code's projection is the keys only (`test_the_index_reads_keys_only_and_filters_on_the_erasure` pins it). Never the deployment's day or id partitions, another index, or an attribute beyond the keys and the filter's |
| Participants table | The participant erasure's calls only, each pinned by `dynamodb:LeadingKeys` to the deployment's and one workspace id's partitions (the pattern matches any one workspace id; only the code holds a job to its own; `lib/stacks/retention-participants.ts`): `GetItem`, `Query` and `ConditionCheckItem` of the address guards and people (`EMAIL#*`, `PERSON#*`); `Query` of the people index's `PEOPLE` partitions, of `pk`, `sk`, `gsi1pk` and `gsi1sk` only (`SPECIFIC_ATTRIBUTES` required), and of the asks' listings (`ASKS`, a workspace's `WS#<ws>#ASKS`), of those and `created_by_email` only; `GetItem` of `AUDIT#tombstone#participant` (the workspace layer's tombstone put asks for a taken key's row); `PutItem` of `AUDIT#tombstone#participant` and `AUDIT#delete` only; `UpdateItem` of a person's `list_ids`, a list's `member_count` and an ask recipient's `response_token_hash` and `error` only (`PERSON#*`, `LIST#*`, `ASK#*`; no returned values), and, in a statement of its own, of an ask's `created_by_email` only (`ASK#*`); `DeleteItem` of `EMAIL#*`, `PERSON#*`, `LIST#*`, the deployment's `TOKEN#*` and a workspace's `PARTICIPANTS`; `BatchWriteItem` of the deployment's `TOKEN#*` and both scopes' `PROJECT#*` and `PERSON#*` (which would also allow puts there: the code sends deletes only). No Scan. What only the code limits (IAM cannot pin the sort key, nor stop a put from overwriting): the DeleteItem of any row of a workspace's `WS#<ws>#PARTICIPANTS` index (the code deletes the guard's own row, only while no guard is back); the DeleteItem of a list's `META` in `LIST#*` (the code deletes `MEMBER#` rows only); the UpdateItem of an ask's rows, which IAM lets SET those attributes too (the code REMOVEs them); the PutItem of `AUDIT#tombstone#participant` and `AUDIT#delete`, which IAM lets overwrite a row (the code puts only if new) |
| Radar table | `Scan`, `DeleteItem`; `UpdateItem` on the `SETTINGS#radar` partition only (the Radar cache version). In `RetentionReadsPolicy`: the same `UpdateItem` on one workspace id's `WS#ws_<26 ?>#SETTINGS#radar`, and `Query` of one workspace id's `RADAR_OWNED` list and `RADAR#*` partitions (a workspace's own job reads its own Radar reviews by its owner list). In `RetentionPeopleFieldsPolicy`: `GetItem` of `SETTINGS#radar`, `RADARSCAN` and one workspace id's `WS#ws_<26 ?>#SETTINGS#radar` and `WS#ws_<26 ?>#RADARSCAN` partitions only, and `UpdateItem` there touching `pk`, `sk`, `updated_by` and `requested_by` only, asking for no returned values (an erasure by email's REMOVE of who saved or started a row) |
| Projects table | No `Scan` (the operator's backfill Scans with its own credentials); `Query` of `gsi1-by-type`'s `TYPE#PROJECT` partition only, of `pk`, `sk`, `gsi1pk` and `gsi1sk` only (`SPECIFIC_ATTRIBUTES` required), and `BatchGetItem` of `PROJECT_IDS` only, of `pk` and `sk` only when the request names attributes (IAM cannot refuse a batch that names none; the code keeps it to the keys) (the `registries` phase's check that `PROJECT_IDS` lists every live project); `UpdateItem` (only of the lineage lists, `erased_evidence` and the address and name fields an erasure rewrites, and only on the deployment's and one workspace id's project, comment and link partitions; no delete, no put); `Query` of one workspace id's `PROJECT_IDS`, `PROJECT#*`, `DCOMMENTS#*`, `DOCSHARE_IDS`, `DOCSHARE#*` and `LIBRARY` partitions (a workspace's lineage marks and addresses), and of the deployment's `PROJECT#*`, `DCOMMENTS#*`, `DOCSHARE#*`, `PROJECT_IDS`, `DOCSHARE_IDS`, `COMMENT_SERIES_IDS` and `LIBRARY`, of the attributes its reads project only (`dynamodb:Attributes`, with `dynamodb:Select` `SPECIFIC_ATTRIBUTES` required); no other index. Its attribute-limited UpdateItems ask for no returned values (`dynamodb:ReturnValues` `NONE`) |
| Feature requests table | `Scan`, `GetItem`, `Query`, `UpdateItem` (de-identifies board rows, recounts totals; the table only, no index); `PutItem` / `DeleteItem` under `FR#*` and one workspace id's `WS#ws_<26 ?>#FR#*` only (re-keys an erased +1); in `RetentionMigrationPolicy`, a workspace's own job's keys-only `Query` of its board listing |
| Workspaces table | `Scan` (finds the membership rows that hold an erased email); `Query` of the `WORKSPACES` listing only (the workspaces an erasure by email walks); in `RetentionMigrationPolicy`, `GetItem` of a `META`'s status, of the `default` slug's guard, of the move's mark, freeze row and hold, and of the records `erase_gone_copies` reads, and `GetItem` / `UpdateItem` of a `WS#<ws>` row's keys and `link` only (the default workspace's saved review links); in `RetentionReadsPolicy`, `GetItem` of a `META`'s `created_at` only (`pk`, `sk`, `created_at`, a projection required: where a workspace erasure's day walk starts); `UpdateItem` pinned to `WS#*` and the attributes `email` and `name` (de-identifies a `MEMBER#` row). No put, no delete; the audit-row guard denies it any `AUDIT#` row |
| Raw bucket | In `RetentionWalksPolicy`, `GetObject` of a workspace's `ws/ws_<26 ?>/projects/*/product_docs/raw/*.md`, `…/raw/*.txt` and `…/extracted/*` (an erasure by email reads its text documents for the address), of the deployment's `projects/*/product_docs/extracted/*`, and of the Documents Library's `library/*/extracted` and `ws/ws_<26 ?>/library/*/extracted` only; `DeleteObject` and `DeleteObjectVersion` on `raw/*`, `silver/*` and each workspace's `ws/ws_<26 ?>/raw/*`, `ws/ws_<26 ?>/silver/*` and `ws/ws_<26 ?>/exports/*` (one workspace id per pattern: IAM's `*` also matches `/`), `AbortMultipartUpload` under a workspace's exports, and, in `RetentionListingsPolicy`, `ListBucketVersions` with those prefixes and `ListBucketMultipartUploads` on the bucket (it takes no prefix condition: upload keys and ids only; the code lists one workspace's exports). The whole-file uploads are under `raw/`: the code deletes one only for a whole-source erasure of its own source. The workspace prefixes are reached by an erasure by email, a workspace's own erasure and a retention window (D5, legal obligations), never by any other erasure (in code). An explicit Deny refuses the role's deletes under `ws/ws_<26 ?>/raw/s3_import/*`: a workspace's S3 import original is never deleted by the worker's own role; an erasure by a value rewrites one through `RetentionWorkerImportRewriteRole` alone (trusted by this role only; `sts:AssumeRole` on it in this role's inline policy; it holds `GetObject`, `PutObject` and `DeleteObjectVersion` on `ws/ws_<26 ?>/raw/s3_import/*`, `ListBucketVersions` with that prefix and the bucket key's `Decrypt` and `GenerateDataKey`, nothing else). With the voice personas (`lib/stacks/retention-voice-scratch.ts`): `ListBucket` and `ListBucketVersions` of `scratch/voice/` and one workspace id's `ws/ws_<26 ?>/scratch/voice/`, `GetObject` of each session's `evidence.json` there, and `DeleteObject` / `DeleteObjectVersion` under those two places |
| Aggregates table | `GetItem`, `PutItem` (also each tombstone), `UpdateItem`, `Query`, `BatchGetItem` (the lineage pass's tombstone lookups); the same `Query` reads the pin forms (`FEEDBACK_FORM`, keys only) and each form's pins (`PINS#*`, a workspace's `WS#<ws>#…` copies), and the same `UpdateItem` rewrites a pin's `replies`: no new grant, and no Scan or delete of a pin (`retention-policy-evaluation.test.ts`); `DeleteItem` in the test responses' partitions only (`dynamodb:LeadingKeys` `FEEDBACK_FORM_TEST` and one workspace id's `WS#<ws>#FEEDBACK_FORM_TEST`: the forms' test responses, which those partitions hold alone) and in the prioritization boards' partitions (`PRIORITIZATION`, `PRIORITIZATION_BALLOTS` and one workspace id's `WS#<ws>#PRIORITIZATION` and `WS#<ws>#PRIORITIZATION_BALLOTS`: the erased person's ballots; the `lineage_ack` and `updated_by` updates and the job's `AUDIT#tombstone#prioritization` records are the table's `UpdateItem` and `PutItem` above; IAM cannot pin the sort key, so the delete reaches any row of a board: the code deletes the erased person's ballots only, each conditioned only on still existing), and in one workspace id's senders' listing (`WS#<ws>#EMAIL_SENDER_KEYS`, 8.00.00: each erased sender row's directory row; IAM cannot pin the sort key, so the delete reaches every sender's directory rows of that workspace and nothing else) and, for the rows listed before the upgrade until their `ttl`, its watermark directory (`WS#<ws>#WATERMARK_KEYS`: each erased sender row's directory row; IAM cannot pin the sort key, so the delete reaches every plugin's directory rows of that workspace: the code deletes the erased address's `email_intake#sender#…` keys only, TENETS.md tenet 6's gaps), no other delete: never a form's definition, revision or funnel row (`FEEDBACK_FORM`) |
| Watermarks table | `DeleteItem` alone, in the role's own policy, pinned by `dynamodb:LeadingKeys` to the email inbox's sender rows (`email_intake#sender#*` and one workspace id's `WS#ws_<26 ?>#email_intake#sender#*`): an erasure by email deletes the address's per-sender counters of the last six days by their exact keys (`lambda/jobs/retention/email_senders.py`). No GetItem, Query, Scan or write; IAM reaches every sender's row there, `domain:` buckets included, and the code deletes only the erased address's keys (TENETS.md tenet 6's gaps); `EMAIL_SENDERS_TABLE` |
| User pool (every build, in `RetentionReadsPolicy`) | `cognito-idp:AdminGetUser`: one account by the erased address, at most two calls (as typed, then lower-cased; the prioritization ballots' person, and the agents' memory's), never a listing. IAM cannot hold it to the erased address: only the code does |
| Agents and engineering tables (with the engineering agents, on by default; the reads and updates in the managed policy `RetentionEngineeringPolicy`, attached to this role alone, the puts and the delete in its inline policy) | Every partition below is under each engineering scope the erasure's grants name (`lib/utils/migration-default.ts` `erasureScopesOf`): `<scope>` is `default` and (8.00.00 per workspace) any one workspace id (`ws_<26 ?>`, never a bare `*`), whatever the flags: every workspace's engineering data is the erasure's. voc-agents: `Query` and `UpdateItem` of `ISSUE_RUN#<scope>`, of `pk`, `sk`, `feedback_id`, `engineering_run_id`, `erased_evidence` only. voc-engineering: `Query` of `WS#<scope>#RUNLIST#*` and `WS#<scope>#RUN#*`, `UpdateItem` of `WS#<scope>#RUN#*`, of `pk`, `sk`, `feedback`, `erased_evidence` only; `Query`, `UpdateItem` (of the attributes that name a person) in `WS#<scope>#AMEM#*`, and one statement of `PutItem` (a re-keyed confirmation row) and `DeleteItem` (a person's row) there held to a confirmation row's attributes (a delete names none); `PutItem` of `AUDIT#tombstone#agent_memory_person` and `AUDIT#delete` (voc-engineering under the audit-row guard). For the runs' actors (`engineering_actors.py`): `Query` of the runs list and run partitions of `pk`, `sk`, `status`, `started_by`, `stop_requested_by`, `parent`, `actor`, `posted_by`, `updated_by`, `lease_agent`, `by` only, `SPECIFIC_ATTRIBUTES`, and `UpdateItem` of the same partitions of those but `status` (a child run's list row's `parent.by` among them), asking for no returned values (IAM cannot pin the sort key or the value: the code sets only the person's sub, to the marker, on an ended run; TENETS.md tenet 6's gaps). The engineering workspace bucket (voc-eng-workspace, `lib/stacks/retention-engineering-objects.ts`): `ListBucketVersions` (in `RetentionListingsPolicy`) and `DeleteObjectVersion` under each scope's `ws/<scope>/runs/` and `ws/<scope>/reports/` only. Only the code holds a workspace's own job to its own scope (`engineering_scopes.py`, `fixed_scopes`) |
| Agents table, every build (in `RetentionPeopleFieldsPolicy`) | `Query` of the listing index's `AGENTS`, `WORKFLOWS` and one workspace id's `WS#ws_<26 ?>#AGENTS` / `#WORKFLOWS` partitions, of `agent_id`, `workflow_id` and the keys only; `Query` of `AGENT#*`, `WORKFLOW#*` and their `WS#ws_<26 ?>#…` forms, of the keys and the people fields only (`created_by`, `updated_by`, `paused_by`, `by`, `username`, `requested_by`, `updated_by_username`, `archived_by`, `saved_by`, `saved_by_username`, and a run's `decision`; `SPECIFIC_ATTRIBUTES` required), and `UpdateItem` there touching those only, asking for no returned values. The listing `Query` also of `PLANS#*` and (8.00.00) `PLANSHIDDEN#*` (the person's plans, keys only); `Query` of
one workspace id's `WS#ws_<26 ?>#AGENT_REGISTRY` (keys only), `GetItem` of `PLAN#*` and (8.00.00, where a workspace's
plans are keyed now) one workspace id's `WS#ws_<26 ?>#PLAN#*` (a workspace's plan's `META`; a plan's text and approver
fields read and written at both, as below) and
of `PLANCAP#*` (its key only; the inline policy's `DeleteItem` of `PLANCAP#*`, the cap row, after its tombstone); `Query` of `RUN#*` and `WS#ws_<26 ?>#RUN#*` of `pk`, `sk`, `kind` and `summary` only (`SPECIFIC_ATTRIBUTES` required) and `UpdateItem` there of `summary` only (a decided run's journal line); `UpdateItem` of `PLAN#*` touching `approver_sub`, `approver_username` and `gsi1pk` only (never the `PLANCAP#*` cap rows); each asking for no returned values. What only the code limits: IAM cannot pin the sort key (a journal partition's transcript rows, a plan's steps) or the values written |
| Projects table, the people fields (in `RetentionPeopleFieldsPolicy`) | `UpdateItem` of the deployment's `PROJECT#*` and one workspace id's `WS#ws_<26 ?>#PROJECT#*` partitions touching `copied_from` only (a persona's copier REMOVEd), asking for no returned values; the rows are read by the projects' Queries above (`copied_from` among the deployment Query's attributes). IAM cannot pin the sort key: the code writes a `PERSONA#` row's `copied_from.copied_by` only |
| KMS | Encrypt/decrypt |
| Lambda | Invoke itself, and `voc-users-api` by name (`InvokeUsersForAccounts`, `USERS_FUNCTION`: the person's accounts) |
