# Participants

Participants are the people a product team can email to ask for feedback: employees, paid participants, beta
customers, sales people, customers. They belong to a workspace (since 8.00.00): each workspace has its own people,
lists, project links, asks and settings, which only its admins (and a platform admin who entered it) see and change.
Outside a workspace (a deployment from before workspaces, not migrated yet) they are the deployment's: only an
administrator reads them (people, lists, asks), and every signed-in user can still add them. People can be brought
into a project (directly or through a list), and an **ask** emails them a feedback form or a link. Answers to a form
link are attributed to the person and the ask.

Pages: **Participants** in the sidebar (Validate section, `/participants`; in a workspace its admins', outside one
an administrator's, `pages/Participants/useManagesParticipants.ts`: anyone else's page says why and shows no
participant), and a project's **Participants** tab (`/projects/{id}/participants`; for anyone
else the same notice). The unsubscribe page is `/unsubscribe` (public).

## Setup

| What | Where |
|---|---|
| Sending email | Deploy with `-c emailFrom=noreply@your-domain.example`. The SES identity of that domain must be **verified**, and the account **out of the SES sandbox** in the deployment region; otherwise SES refuses every send. Without `emailFrom`, everything works except asks (`409 email_not_configured`); the feedback boards' sign-in then uses Cognito's own sender ([feature-requests.md](feature-requests.md#sign-in-a-separate-user-pool)). |
| External people, daily cap, sender name | Administration → Privacy & access → Boards → Participant email (`/admin/access/boards#participants`; in a workspace Workspace settings → Feedback boards, `/workspace-settings/boards`), or `PUT /participants/settings` (admin) |
| Company domains | Administration → Privacy & access → Boards → **Company domains** (`/admin/access/boards#domains`; in a workspace Workspace settings → Feedback boards), or `PUT /participants/settings` (admin) |

Settings (`SETTINGS` / `engagement` in the participants table):

| Field | Default | Rule |
|---|---|---|
| `company_domains` | `[]` | Up to 20 lower-case domains. Also the audience of every `company` [feedback board](feature-requests.md#who-sees-a-board) and part of the boards' sign-up rule (an exact domain match; a subdomain is a different domain). Edited with the boards in the UI. |
| `allow_external_people` | `true` | When false, a NEW person must have a company-domain address (for anyone but an administrator, a known one too: the email probes). Existing people are never removed. |
| `daily_send_cap` | `500` | 1–5000 emails per UTC day, for the scope's own asks, counted apart per scope (a workspace's `SENDCOUNT#{day}` / `SCOPE#{ws}`, the deployment's own asks' `SCOPE#deployment` since 8.00.00); in a workspace at most `workspace_daily_max` (a larger one is refused on save, 400, and a stored one counts as that maximum; the settings read answers it as `daily_send_max`); every scope's together stay under 5,000 a day, the deployment's ceiling (`COUNT`). A non-administrator's own asks also stop at **50 emails a UTC day** (fixed; an administrator, who sets this cap, is bounded by it alone; `PER_SENDER_DAILY_CAP` in `shared/participants_asks.py`): checked before queueing (429 `sender_daily_cap`) and on every send (that recipient fails with `sender_daily_cap`), counted in `SENDCOUNT#{day}` / `SENDER#{sub}` |
| `sender_name` | the brand name | Up to 80 characters, the From display name |
| `workspace_daily_max` | `1000` | The deployment's row only (8.00.00): 1–5000, the most one workspace's `daily_send_cap` may be, so no one workspace's asks use up the 5,000 every scope shares. Set by the deployment's administrators (`PUT /participants/settings` without `X-Workspace-Id`; in the app, Administration → Privacy & access → Boards → Participant email → Workspace daily maximum); refused in a workspace (400), where the card's daily send limit takes it as its maximum and shows that 400 under the field. |

## API

All routes need the app's Cognito sign-in (`/participants/*` is behind the main authorizer), except
`POST /unsubscribe`. Errors use the API's usual `{success: false, error}` body.

**In a workspace** (a request with `X-Workspace-Id`, every request of a deployment born on workspaces) every route
acts on that workspace's own rows, never another's or the deployment's (`shared/participants_access.py`
`participants_scope`). Only its admins, and a platform admin who entered it (checked live, the entry audited), may
call them: an editor or a viewer gets **403** "A workspace's participants are its admins' to see and change: ask an
admin of this workspace.", and a non-member the workspace's one 404. The settings read is any member's. An ask's
project and a link's project are the workspace's own (another scope's project id is a 404), an ask's form is one of
the workspace's forms (`form_not_found` otherwise), and its emails use the workspace's settings (sender name, daily
cap). The cap counts the workspace's own emails (`SENDCOUNT#{day}` / `SCOPE#{ws}`), so another workspace's sends never
use it up, and is at most the deployment's `workspace_daily_max` (1,000 by default); the deployment's own asks count
apart too (`SCOPE#deployment`), so workspaces' sends never use up the deployment's cap; every scope's emails together stay under the deployment's ceiling of 5,000 a day (`DEPLOYMENT_DAILY_CEILING`
in `shared/participants_asks.py`, the most one scope may set), on the deployment's one sending account, whose SES quota
stays the deployment's by design. The ceiling is decided (owner, 2026-12-26): 5,000 emails a UTC day for every scope
together, fixed in code, not a setting, because every scope sends from the one SES account and its sending reputation
is shared; a deployment that needs more raises its SES quota and the constant together, in a release. A person's own 50 a day is theirs whichever scope they send in. The admin rules below ("admin", "an administrator's") mean
the workspace's admin there.

**Outside a workspace** access is "every signed-in user" unless the table says otherwise; every read of people,
lists or asks is an administrator's, refused to anyone else with **403** "Participants are shared across the
deployment, so only an administrator can see people, lists and asks." Project writes use the project's access (edit;
404 without view); the project read is an administrator's.

| Method | Path | Access | Body → answer |
|---|---|---|---|
| GET | `/participants/settings` | any | `{settings, email_enabled, board_enabled, board_url}` |
| PUT | `/participants/settings` | **admin** | any settings fields → `{settings}` |
| GET | `/participants/lists` | **admin** (read) | `{lists}` (by name) |
| POST | `/participants/lists` | any | `{name, description?, kind}` → 201 `{list}`. `kind`: `employees`, `paid`, `beta`, `sales`, `customers`, `requesters`, `custom` |
| GET | `/participants/lists/{list_id}` | **admin** (read) | `{list, members}` (up to 2000) |
| PUT | `/participants/lists/{list_id}` | any (their own list; an admin, any) | `{name?, description?, kind?}` → `{list}` (an administrator's: the stored list; anyone else's: `list_id` and the fields sent) |
| DELETE | `/participants/lists/{list_id}` | **admin** | the list, its memberships and project links. The people stay. |
| POST | `/participants/lists/{list_id}/members` | any (their own list; an admin, any) | `{person_ids? (an administrator's), people?: [{email, name?, company?, title?, tags?}], origin?: 'manual' \| 'assistant'}` (≤ 200; `origin` of the people it creates, default `manual`, the assistant's card sends `assistant`, anything else 400 — `feature_request` is set by the board only) → an administrator's `{added, already, created, rejected: [{email, reason}]}`; anyone else's `{accepted, rejected}` (the email probes, below) |
| DELETE | `/participants/lists/{list_id}/members/{person_id}` | **admin** (by id: the email probes) | `{success: true}` |
| GET | `/participants/people?q=&list_id=` | **admin** (read) | `{people}` (≤ 500; `q` matches email, name, company) |
| POST | `/participants/people` | any | `{email, name?, company?, title?, notes?, tags?, list_ids? (their own; an admin's, any)}` → an administrator's 201 `{person}` or 409 for a known email; anyone else's 201 `{person: {email, the fields sent, list_ids}}` either way, a known person joining the lists named, their stored fields untouched (the email probes, below); 400 `external_not_allowed` |
| GET | `/participants/people/{person_id}` | **admin** (read) | `{person, lists, asks}` |
| PUT | `/participants/people/{person_id}` | **admin** (by id: the email probes) | `{name?, company?, title?, notes?, tags?}` → `{person}`. The email cannot change. |
| DELETE | `/participants/people/{person_id}` | **admin** | erasure (below) |
| GET | `/participants/projects/{project_id}` | **admin** (read) | `{lists, people, reach}`. `reach` = distinct active people across the linked lists and people. |
| POST | `/participants/projects/{project_id}` | edit | `{list_ids? (their own; an admin's, any), person_ids? (an administrator's), people?}` → an administrator's: the GET shape + `created`, `rejected`; anyone else's `{accepted, rejected}` (the email probes, below) |
| DELETE | `/participants/projects/{project_id}/lists/{list_id}`, `/people/{person_id}` | edit | `{success: true}` |
| POST | `/participants/asks` | any (edit when `project_id`) | `{project_id?, list_ids?, person_ids? (an administrator's), subject (≤ 160), message (≤ 4000), link: {kind: 'form', form_id} \| {kind: 'url', url}, dry_run? (an administrator's)}` → 202 `{ask}` (with `dry_run: true`: every check, nothing written or sent, 200 `{dry_run: true, ask}`; anyone else's dry run: 403) (without its `counts` to anyone but an administrator when it names lists, which must be their own: the email probes) |
| GET | `/participants/asks?project_id=` | **admin** (read) | `{asks}` (newest first, ≤ 200) |
| GET | `/participants/asks/{ask_id}` | **admin** (read) | `{ask, recipients: [{person_id, email, name, status, sent_at, responded_at, error}]}` |
| POST | `/participants/asks/{ask_id}/cancel` | its sender or an admin (anyone else: 404, as for an unknown ask) | while `queued` or `sending` → `{ask}` (`cancelled`; without `counts` to anyone but an administrator); `409 ask_finished` after |
| DELETE | `/participants/asks/{ask_id}` | its sender or an admin (anyone else: 404) | once finished or cancelled → `{success: true}`: the ask, its recipients, their mirrors and response tokens go, the unsubscribe tokens stay, and its `AUDIT#delete` record keeps who deleted it, when, who sent it and its counts; `409 ask_sending` while it is queued or sends |
| POST | `/unsubscribe` | **public** | `{token}` or `?t=` → always 200 `{success: true}` |

Every Person carries `list_ids`. `rejected` / `skipped` reasons: `invalid_email`, `external_not_allowed`. An address that is already known
resolves to that person, unsubscribed or not; they stay a member and are skipped when an ask is sent.

**The email probes:** a write by anyone but an administrator never tells whether an email is already one
of the scope's people. A known address and a new one get the same status and the same body:
- the people POST answers what was sent (no stored row, no id, never the 409); a known address joins the lists named,
  and the fields sent for it are not stored (its stored ones stay: the person is the scope's);
- an add or a project link answers only how many went ahead (`accepted`: the distinct addresses taken) and what was
  refused;
- an external address is refused whether it is known or not, so anyone else can no longer add a known external person
  (an administrator's add still takes a known external person whatever the settings; a new external address is
  refused for an administrator too while outside people are off);
- an ask naming lists answers no recipients' count, and anyone else's ask is refused (`no_recipients`) and capped
  (`sender_daily_cap`, `daily_cap`) on the people it names, active or not, so a list holding one known, unsubscribed
  address answers as one holding a new address (the send still skips the unsubscribed, and charges the sender's own
  and the deployment's daily counts for the skip as for a send, so neither count tells who was skipped);
- an ask may name only the lists its sender made: another's list is answered as an unknown one (`404`), so its size
  cannot be measured through `too_many_recipients` (a project's editor who is not an administrator asks a linked
  list they did not make the same way);
- `person_ids` are an administrator's to send: anyone else's members add, project link or ask that names one is
  refused with a 403 that says so ("…only an administrator can name people by their id: add them by email instead.",
  `shared/participants_access.py` `refuse_person_ids`, after the route's own checks (the list or project access, an ask's fields),
  before any people lookup). A list's members and an ask's recipients merge an id with its own address, so a held id
  would otherwise test an address against it.

An administrator's answers are unchanged. What still differs, by design: an ask naming only empty lists is refused
(`no_recipients`), which tells a sender that the lists they named are empty, not whether an email is known; a
request that races an erasure or a concurrent create, or the time a write takes, can still differ. The deployment's
daily count (`SENDCOUNT#{day}`) is charged for a non-administrator's skip as for a send, as their own count is,
through the same claim (both counts or neither), so `daily_cap` does not tell a skip from a send (an administrator's
ask is charged only what it sends).
A member's removal by id (`DELETE /participants/lists/{list_id}/members/{person_id}`) and a person's edit by id
(`PUT /participants/people/{person_id}`) are an administrator's too (`require_admin`, a 403 "Admin access
required"): a removal then an ask on the caller's own list would test a held id, and an edit would answer whether one
exists. A project's unlink of a person by id stays its editors'
(`DELETE /participants/projects/{project_id}/people/{person_id}`): it answers the same whether the id is linked,
exists or not, and an ask never reads a project's links. A list anyone but an administrator names or changes must be
their own (`shared/participants_access.py` `refuse_others_lists`): a members add, a list's edit, the people POST's
`list_ids` and a project link's, as an ask's already must; another's is answered as an unknown list (`404 List not
found`), and so is a list that names no maker (a legacy row: an administrator's only).
A list's unlink from a project (`DELETE /participants/projects/{project_id}/lists/{list_id}`) stays its project's
editors', whoever made the list: it answers the same whether the list was linked, and it changes the project only.

Ask refusals: `404 List not found` (an unknown list, or for anyone but an administrator, another's),
`409 email_not_configured`, `400 no_recipients` (nobody active; for anyone but an
administrator, nobody named: the email probes), `400 too_many_recipients`
(more than 500 after de-duplication), `400 form_not_found`, `429 daily_cap` (today's sends plus the active
recipients, for anyone but an administrator every named one, would pass the cap; logged at info level, it is not a fault).

## With the AI assistant

Bulk entry goes through the assistant, not an importer. On Participants, the assistant can read your lists
(`list_participant_lists`), create one (`create_participant_list` {name, kind, description?}) and add people
(`add_participants` {list_id, people: [{email, name?, company?, title?, tags?}]}, up to 200 per card). Paste or
attach a list and ask, for example "make a beta list and add these". Each write is an approval card. The add card
names the list and shows every row, scrollable; a repeated email collapses to its first row with a note. Invalid
addresses, more than 200 rows and an unknown list are refused before any card. After approval the card reports
added, already on the list, created and rejected (with the reason). Known addresses are reused and nobody is
emailed. The tools are offered only to the administrators of the scope you are in (the `participants` pack is
admin-only since 8.00.00): inside a workspace its admins, outside one the `admins` group, since each precheck reads
the lists, which only they may read. They are not plan steps and not on `/mcp/global`. The read
`list_participant_lists` is a plan think step's too since 8.00.00, as the approver, and only for an approver in
`admins`: `participants` is an admin-only plan pack, so only an administrator approves such a step, and the conductor
re-checks `admins` before it and stops the plan when the approver no longer is one; inside a workspace the route then
reads its lists only for the workspace's admin ([assistant-plan-mode.md](assistant-plan-mode.md)). Removing
people, deleting lists and sending asks stay on the page. `voc-chat-stream` invokes `voc-engagement-api` as the
caller for them (`ENGAGEMENT_FUNCTION`).

## Sending

`POST /participants/asks` writes the ask and one `queued` recipient row per person, then the engagement
Lambda invokes itself asynchronously to send. Each invocation sends at most 200 emails, at most 10 per second,
and continues in a new invocation from the last recipient it handled. Per recipient:

| Recipient | Status (error) |
|---|---|
| Unsubscribed | `skipped_unsubscribed` |
| Erased since the ask was made | `failed` (`erased`) |
| Today's cap reached while sending | `failed` (`daily_cap`) |
| SES refused the email | `failed` with the SES error code only (for example `MessageRejected`), never the message |
| Sent | `sent`, then `responded` when they answer the form |
| Still queued when the ask was cancelled | `cancelled` |

The ask ends `sent`, or `failed` when nothing was sent and something failed, or `cancelled` (its sender's or an
administrator's cancel, which the job's finish never overwrites). A recipient moves out of `queued` only once, so
a repeated job never emails anyone twice.

**Cancelling and deleting.** The job reads the ask (one strongly consistent GetItem of its `META`, projected to
its status) before each queued recipient, so a cancel stops the send before the next email; whatever was already
handed to SES is sent, and an administrator's answer counts it. What is still queued settles `cancelled` when the job
meets the cancel (at its next send, or at its next invocation); there is no `cancelled` count, the recipients' own
status says it (the five counts stay as every reader knows them). The cancel records who and when (`cancelled_by`,
not shown; `cancelled_at`). Load: one more read per queued recipient (at most 500 an ask, 10 a second). A cancelled
ask can be deleted at once: its job, if still running, writes nothing to it afterwards (each count, settle, token
mark and finish is conditional on its row existing), and a response token it minted while the delete ran is left
but attributes no answer (the form's attribution reads the token's recipient row too: one more GetItem per
attributed answer). One email may still go: the one whose check came just before the delete, as with a cancel; it is
in no recipient row and in no count but the day's, and the job logs it ("Ask email sent to a recipient no longer
queued", ids only). The delete's `AUDIT#delete` record is written first and once.
An email already sent keeps a working unsubscribe link: a delete never removes an unsubscribe token. Answers already
submitted are feedback data: a delete leaves them. A sender's delete also removes the deployment's record of whom
the ask emailed, by design (its `AUDIT#delete` record keeps who sent it and the counts). An administrator may cancel or delete any ask, one the
ask's detail hides for its deleted project included. A dry run (`dry_run: true`), an administrator's, answers exactly
what the real ask would, refusals included, so a live check can run the ask route without sending or leaving
anything; anyone else's is a 403, since a free, traceless run would let a caller repeat an ask's answers. Known and accepted:
a cancel's or a delete's 200 or 409 tells the sender whether their ask's job has finished, which their own inbox
also does. A skipped (unsubscribed) recipient is not paced like a sent one (10 a second), so when the job finishes
depends a little on how many of the sender's own list are unsubscribed.

## The email

One email per recipient, through Amazon SES v2 (`SendEmail`):

- From `"{sender_name}" <emailFrom>`, Reply-To the asker's verified email (`created_by_email`, never shown), as
  the ask holds it when each email goes: once an erasure by email of that address removed it (below), the ask's
  later emails have no Reply-To; those already sent keep theirs.
- Subject = the ask's subject. A text and an HTML body: the message (HTML-escaped), one button to the link,
  and the footer "You get this because {sender_name} added you to a participant list. Unsubscribe: …".
- `List-Unsubscribe: <{api}/unsubscribe?t=…>` and `List-Unsubscribe-Post: List-Unsubscribe=One-Click`
  (RFC 8058), so mail clients show their own unsubscribe button. The footer links the app's `/unsubscribe` page.
- A form link opens the form's public widget page, `{api}/feedback-forms/{form_id}/iframe?r={token}`. The page
  passes the token to the widget and removes it from the address. The answer is stored with
  `metadata.participant = {person_id, ask_id, project_id?}`, and the recipient becomes `responded` (counted
  once). A URL link is sent as given and is not attributed.

**Bounces and complaints**: the SES account-level suppression list stops further sends to an address that
bounced or complained. Those sends then fail with an SES error code on the recipient row. Turn the list on for
bounces and complaints in the SES console (Configuration → Suppression list) if it is not already on.

## Data model

Table `voc-participants-<suffix>` (pk/sk, index `gsi1`, TTL `ttl`, the Core KMS key, point-in-time recovery):

| pk | sk | Item |
|---|---|---|
| `PERSON#{id}` | `META` | the person: email (as given), name, company, title, notes, tags, status `active`/`unsubscribed`, origin `manual`/`assistant`/`feature_request`, created/updated, `list_ids` (kept with every membership change, so lists show without a query per person). Bookkeeping: `project_ids`, `token_hashes`, `unsub_token_hash` |
| `EMAIL#{sha256(lower-case email)}` | `PERSON` | uniqueness guard, written in the same transaction as the person |
| `PERSON#{id}` | `LIST#{list}` / `ASK#{ask}` | the person's memberships and asks |
| `LIST#{id}` | `META` / `MEMBER#{person}` | the list (with `member_count`, `project_ids`) and its members |
| `PROJECT#{project}` | `LIST#{list}` / `PERSON#{person}` | the project's linked lists and people; a project's delete removes them, each list's and person's `project_ids` first ([project-workspace.md](project-workspace.md#deleting)) |
| `ASK#{id}` | `META` / `RCPT#{person}` | the ask (with `counts`) and each recipient's status |
| `TOKEN#{sha256(token)}` | `RESPONSE` / `UNSUB` | what a token in an email may do |
| `SETTINGS` | `engagement` | the settings above |
| `SENDCOUNT#{day}` | `COUNT` / `SENDER#{sub}` | emails sent that UTC day, every scope's, and those of one sender's asks (each expires after 3 days; `lambda/shared/participants_asks.py`) |
| `SENDCOUNT#{day}` | `SCOPE#{ws}` / `SCOPE#deployment` | one workspace's emails that UTC day, or the deployment's own asks' (8.00.00), held to that scope's own `daily_send_cap` (expires after 3 days) |
| `AUDIT#delete` | `participant_list#{list_id}` or `{iso time}#{uuid}` | one row per deleted list (`participant_list`, `{list_id}`, once however often its delete is retried; a workspace's key `participant_list#{ws}#{list_id}`) and per removed member (`participant_list_member`, `{list_id, person_id}`, a new row each removal): ids and the actor's `{sub, kind}` only, no `ttl`, written before the delete (8.00.00: one that cannot be written deletes nothing, the `503` `delete_not_recorded`; [project-workspace.md](project-workspace.md#deleting)) |
| `AUDIT#delete` | `participant_ask#{ask_id}` | one row per deleted ask (`participant_ask`, `{ask_id, created_by, created_at, project_id?}`, the actor, its counts), put only if absent, so a retried delete keeps one |
| `AUDIT#delete` | `participant#{sha256(person id)}` | one row per erased person (`participant`, `{person_id}`, the legal basis as `reason`), put only if absent, so a retried erasure keeps exactly one |

Every key above is built in `voc-datalake/lambda/shared/participants_keys.py` (the asks' and tokens' in
`participants_asks.py`), except `SETTINGS` (`participants_settings.py`) and `AUDIT#delete` (`delete_audit.py`). In a workspace the rows are the workspace's own (`WS#{ws}#PERSON#…`,
`WS#{ws}#EMAIL#…`, `WS#{ws}#LIST#…`, `WS#{ws}#LISTS`, `WS#{ws}#PEOPLE`, `WS#{ws}#PROJECT#…`), listed in the
workspace's index `WS#{ws}#PARTICIPANTS`; so are the engagement settings (`WS#{ws}#SETTINGS`), the asks
(`WS#{ws}#ASK#…`, `WS#{ws}#ASKS`) and the tokens (deployment-wide `TOKEN#…` rows naming the workspace, listed
in its index). Every route writes them for a request naming the workspace (8.00.00), and an ask's send job carries
the workspace in its event (`workspace_id`); each email counts against the workspace's own count and every scope's
under the deployment's ceiling, on one sending account ([multi-workspace.md](multi-workspace.md#the-project-plan-phase-3)).

**In a workspace's export** (8.00.00, `voc-datalake/lambda/jobs/workspace_export/participants.py`, entity
`participants`): its `WS#{ws}#SETTINGS` rows (`engagement`, `board_audience`), then each person, list and ask its
index names, with their memberships, recipients and mirrors, each row kind with only the fields it lists. Never an
address guard (`EMAIL#…`) or a token's row, a person's `email_lc`, `token_hashes`, `unsub_token_hash` or
`project_ids`, a list's `project_ids`, an ask's sender address (`created_by_email`), `api_base`, `cap_sender` or
`cancelled_by`, a recipient's `response_token_hash`, nor the listing index's keys. A project's links are in
`project_lists`.

## Privacy

- **Personal data**: people's emails, names, companies, titles, notes and tags. Readable in a workspace by its
  admins (and a platform admin who entered it) only, outside one by a deployment administrator only; never by a
  feedback board. Logs carry ids and counts,
  never an address or a token.
- **Tokens**: each email carries two random tokens (32 characters): one unsubscribes the person, one attributes a
  form answer to the recipient. They grant nothing else and are not sign-in credentials. Only their SHA-256 is
  stored; the plaintext exists only in the email.
- **Unsubscribe**: always answers 200, whatever the token, so it never says whether an address is known. An
  unsubscribed person stays visible (marked) and is skipped by every later ask. They are never re-subscribed by
  being added again.
- **Erasure** (`DELETE /participants/people/{id}`, admin) deletes the person, the email guard, every
  membership (both sides, `member_count` adjusted), the project links, every token and the person's ask mirrors.
  Each recipient row keeps only `person_id` and its status, so an ask's counts stay correct while nothing on it
  identifies the person. Answers already submitted are feedback data: erase them with Administration → Privacy & access → Source policies
  (the erasure panels, [source-policies.md](source-policies.md)).
  The request body states the erasure's legal basis, `{"legal_basis": "GDPR art. 17 request #123"}` (required, at
  most 300 characters, never the person's name or email; **400** without it; the person's dialog asks
  for it). Before anything is deleted the erasure is recorded in voc-participants, with no email or name: a
  tombstone `AUDIT#tombstone#participant` / `<sha256 of the person id>` (`legal_basis`, `actor` `{sub, kind}`,
  `deleted_at`) and the `AUDIT#delete` row every workspace delete writes (`kind: participant`, target `{person_id}`
  (the opaque id the ask's recipient rows keep too), the basis as its `reason`; `shared/delete_audit.py`). Neither has a `ttl`.
  Some HTTP clients, proxies and API tools drop the body of a `DELETE` request (RFC 9110 gives it no defined
  meaning) and send none: the route then answers **400** (no `legal_basis`) and deletes nothing. Send the body with
  `Content-Type: application/json` from a client that keeps it (the SPA, `curl -X DELETE -d '{…}'`, `fetch`).
- **Erasure by email**: an erasure by email without a source (Administration → Privacy & access,
  `POST /settings/erasure`) erases, the same way, every person the address names in the deployment and in every
  listed workspace (a workspace's own erasure: in that workspace): the one its guard names and any the scope's people
  index lists under the address (a person whose cut erasure already removed its guard), with the job as the actor
  (`{sub, kind: erasure, job_id}`). The erasure also de-identifies the person's board requests and +1s first (the
  deployment's job every scope's, a workspace's own job its own boards' through its request listing:
  `jobs/retention/boards.py`), its customer contacts included, so a
  later promote of a request they supported, or named as its contact, does not make them a participant again. Since
  8.00.00 an erasure by id here does too: before the person is erased, the route starts one erasure job of the
  address their row stores, limited to the boards' own source (`feature_requests`), under the same legal basis and in
  the same scope (`lambda/shared/participant_supports.py`; listed with the scope's erasures, `origin: participant`), so
  voc-retention re-keys their +1s and removes the address from the requests they filed, their contacts and the list
  audiences. It is started through the settings API, as the caller (`POST /settings/erasure`, a synchronous invoke
  with the caller's own claims and workspace; the PR #606 review, cdk-02), so the settings role is the one API role
  that writes an erasure job row and starts voc-retention, and the route's gate there is the erasure gate's: the
  deployment's `admins`, or the workspace's member admins (a platform admin who entered the workspace without being
  one of its admins is refused, as in Administration). In a workspace it takes the workspace's one-live-erasure lock:
  while another erasure runs there the delete answers **409** (naming the running erasure) and changes nothing. The deployment's erasure also removes the address from every ask its
  holder sent (`created_by_email`, the emails' Reply-To; matched as the guard matches, any case), reading the asks'
  listing a page a step (`gsi1`, `ASKS`, the keys and that address only), each ask recorded first
  (`AUDIT#tombstone#asks` / the ask id in voc-aggregates: the job, its legal basis, the field and `deidentified_at`,
  never the address, and no `deleted_at`: nothing is deleted), then the address removed while the ask still holds it;
  counted as `ask_senders_cleared`. Nothing else of the ask changes. Every workspace's asks are reached too:
  a workspace's own erasure walks its `WS#{ws}#ASKS` listing the same way, and the deployment's walks each
  workspace it lists, a workspace ask's record naming its workspace. `asks` is therefore a reserved source id: no source profile or scraper takes it
  (`shared/source_profiles.py` `RECORD_SOURCE_IDS`), and so is `participant`, the partition of a participant's
  erasure tombstones ([source-policies.md](source-policies.md), the record sources).
