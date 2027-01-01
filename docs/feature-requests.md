# Feedback boards

Boards where people file requests, issues or feedback and add their support (a +1). Admins set up several boards,
each for one team or audience (sales feature requests, customer service issues, a beta programme), and share each
one by its link. Everyone who may use a board sees every request and every support on it; a post shows at once
(there is no moderation). When the team decides to act on a request, an admin **promotes** it into a project:
everyone who supported it (and every contact they named) becomes a [participant](participants.md) of that project,
ready to be emailed for feedback.

Pages: **Feedback boards** in the sidebar (Listen section, `/feature-requests`) lists the boards as cards for app
users; `/feature-requests/{slug}` is one board. People who only use boards sign in at `/board` (the boards they
may use; one board opens directly) and `/board/{slug}`. An open request is a path, `/feature-requests/{slug}/{id}`
(`/board/{slug}/{id}`); a request known only by its id (a document's `[FR:<id>]` citation, Insights) is
`/feature-requests/requests/{id}`, which opens it on its board; the Insights tab is `/feature-requests/insights`
(`login`, `boards`, `insights` and `requests` are reserved slugs). The list's search, status filter and sort stay
in the query, `?q=`, `?status=` and `?sort=`, as do Insights' `?board=&days=`. No query link of 7.09.05 and earlier
(`?request=<id>`, `?tab=insights`) is redirected ([Addresses](document-canvas.md#addresses)).
A signed-out visitor of a board signs in at `/board/login/{slug}[/{id}]` and lands back on it. Admins create and
configure boards in **Administration → Privacy & access → Boards** (`/admin/access/boards`, one board's editor
`/admin/access/boards/{board_id}`), which also holds the company domains (`/admin/access/boards#domains`) and the
participant email (`/admin/access/boards#participants`): the deployment's. Inside a workspace (8.00.00) its admins
configure its own boards, company domains and participant email under **Workspace settings → Feedback boards**
(`/workspace-settings/boards`, one board's editor `/workspace-settings/boards/{board_id}`).

## Using a board

1. **Set it up** (admin): in Administration → Privacy & access → Boards, create a board from a template (below),
   choose its audience, and copy its share link (`/board/{slug}`).
2. **Post**: anyone the board admits files a request with a title, a description and the board's fields. Their
   own +1 is created with it.
3. **Support**: others add a +1 with the fields the board asks for (for example the customer and the deal at
   risk), or edit their own +1. One +1 per person per request.
4. **Triage** (admin): set a request's status, delete requests or +1s, pause or archive the board.
5. **Promote** (admin): turn a request into a project's participants list, ready for an ask.

## Templates and fields

A board starts from a template; its fields and statuses stay editable afterwards. Title and description are always
on. Every other field comes from one fixed catalogue (no free-form schemas), switched on per board and optionally
required. The catalogue, the templates and every check live in ONE module, `lambda/shared/feature_board_fields.py`;
the SPA mirrors it in `frontend/src/api/boardFields.ts` with a lockstep test that reads the Python constants.

| Template | Request fields (✓ = required) | +1 fields | Statuses (first = initial) | Totals per request |
|---|---|---|---|---|
| **Sales feature requests** (`sales`) | customer ✓, deal, impact ✓, amount_usd, contact_email | customer ✓, deal, impact ✓, amount_usd, contact_email, note | new, under_review, planned, shipped, declined | supporters, customers, committed_usd, at_risk_usd |
| **Customer service issues** (`service`) | kind ✓, severity ✓, reference, steps, affected_count | note ("also affected") | new, confirmed, fixed, wont_fix | supporters, affected |
| **Beta feedback** (`beta`) | area ✓, outcome ✓, rating, link | note | new, seen, fixed | supporters, avg_rating |
| **Blank** (`blank`) | none | none | new, done | supporters |

The title (≤ 160 characters) is required on every board. The description (≤ 4000) is always on and **required on
`sales` and `service` boards only** (`DESCRIPTION_REQUIRED_TEMPLATES`; a beta note or a blank-board idea may be just
a title): an empty one is refused with 400 `description is required` on create and on edit. Its hint follows the
template: what the customer needs (sales), what happened and what the customer saw (service), what you tried and
what happened (beta), anything that helps others understand it (blank).

| Field | Value |
|---|---|
| `customer`, `deal` | text ≤ 160 |
| `impact` | `committed`, `at_risk` or `none` |
| `amount_usd` | whole US dollars 0–10,000,000,000; required with a committed / at-risk impact, stored as 0 with `none` |
| `contact_email` | an email address (stored lower-case) |
| `kind` | `bug`, `complaint`, `missing_feature`, `question` |
| `severity` | `low`, `medium`, `high`, `critical` |
| `reference` (booking / order), `area` | text ≤ 80 |
| `steps` | text ≤ 2000 |
| `affected_count` | whole number 1–1,000,000 |
| `outcome` | `works`, `broken`, `confusing` |
| `rating` | 1–5 |
| `link` | an `https://` URL ≤ 500 |
| `note` (+1 only) | text ≤ 1000 |

A board's `fields` is `{request: {<key>: {enabled, required}}, support: {<key>: {enabled, required}}}` (every
catalogue key present; a required field must be on). Statuses are 1–8 `{key, label}`, keys `^[a-z_]{1,30}$`,
labels ≤ 40 characters; a new request starts in the first one.

**Totals** are recomputed from the supports after every change: `supporters` = distinct supporter emails, plus one
for each +1 an erasure de-identified ([Erasure](#erasure)); sales adds distinct customers (case-insensitive) and the
committed / at-risk dollar sums; service adds `affected` (the reporter's `affected_count`, at least 1, plus every
other supporter); beta adds `avg_rating` (the request's rating).

All text is stored and shown as plain text. Only the `link` field is rendered as a link (https only,
`rel="noopener noreferrer nofollow"`).

## Who sees a board

One function decides, `board_access` in `lambda/shared/feature_boards_access.py`:

- **App users** (the app's own pool) use every non-archived board. **App admins** (`admins`) also see archived
  boards and are every board's admin; a board-pool token is never admin, whatever groups it claims.
- **Board-pool users** use a non-archived board whose audience admits their verified email:

| Audience | Admits |
|---|---|
| `company` | an email whose domain is one of the company domains (exact match: `eu.example.com` is not `example.com`) |
| `list` | a domain in the board's `domains` (≤ 50) OR an exact address in its `emails` (≤ 500) |
| `anyone` | any email address that verified itself with the emailed code or link |

A new board's audience is `company` unless the admin picks another. All boards together may list at most 1000
domains and 5000 addresses (a save past that is a 400), the bound of the sign-up row below.

A board someone may not use is invisible: every board and request route answers **404**, never 403, so its
existence does not leak. Non-admins see a board's audience mode only, never its lists.

Only admins create, configure, pause, archive and delete boards.

**Pause** is the temporary stop: a paused board stays visible to its audience (they still sign in, it still counts
in the sign-up audience, its requests and +1s stay readable), but nobody can post a request, add, change or remove
a +1, or edit a request until an admin resumes it. Every such write answers **409 `board_paused`**, admins' own
included, except that an admin may still remove a +1. Admins can still triage a paused board: change a status,
delete a request or a +1, promote a request. The board, its cards and its request dialogs say "Paused: new requests
and votes are closed for now". Pause asks for a confirm; Resume does not. The board records `paused`, `paused_at`
and `paused_by` (the admin; shown to admins only).

**Archive** is the permanent step before delete: it hides a board from everyone but admins and from the sign-up
audience, keeps its requests and stops new posts and +1s (`409 board_archived`). The archive confirm says so. An
admin can restore (unarchive) it. In the app, **Delete is offered only on an archived board** (the API still deletes
an empty board, and `?with_requests=true` archives first, below). Deleting an empty board is one confirm; a board
with requests is deleted together with its requests and every +1 on them, after the admin types the board's name
(the card's Delete on Feedback boards, or Administration → Privacy & access → Boards → the editor's Delete). The
dialog shows how many requests are gone so far; if it stops, pressing Delete again continues (the API:
`?with_requests=true`, below). Projects already created from its requests are kept. Admins can delete any request
or support.

### Deleting

Every delete is recorded in the feature-requests table, one row per artifact, written BEFORE the delete (8.00.00: a
row that cannot be written deletes nothing, the `503` `delete_not_recorded`): `pk AUDIT#delete` / `sk` (a request's
`feature_request#<id>`, once however often its delete is retried, a workspace's `feature_request#<ws>#<id>`; a +1's
and a board's `<iso time>#<uuid>`, a new row each time) with `kind`, `target` (ids only, plus `workspace` for a workspace's delete; the row stays in
the deployment's partition, and since 8.00.00 a copy goes to the workspace's own audit, `AUDIT#WS#{ws}` in
voc-workspaces, which its export carries and its hard delete keeps), `actor` (`{sub, kind}`, never an email; a board-pool user is never `admin`),
`deleted_at` and no `ttl` (`lambda/shared/delete_audit.py`, [project-workspace.md](project-workspace.md#deleting)).
The kinds: `feature_request` (`{request_id, board_id}`, its +1s and kept enrichments go with it;
`reason: board deleted` when its board was deleted with its requests), `feature_request_support`
(`{request_id, support_ref}`, a +1 removed by its owner or an admin; since 8.00.00 the +1 is named by `support_ref`, `sup_` + an HMAC of the request and the +1's id under the deployment's digest key, never by its id, which derives from the supporter's address; a record written before keeps `support_id` until an erasure by email of that address replaces it, see Erasure) and `feature_board` (`{board_id}`, written when
the board itself goes).

A request's delete first marks its row (`delete_started_at`, never shown), so a +1 that arrives while it runs is
refused (404) rather than left behind; a delete cut short leaves the request listed, and running it again finishes.

**A request never moves to another board.** No route or tool changes a request's `board_id`: an edit
(`PUT /feature-requests/{id}`) that names `board` or `board_id` is refused with 400 `A request cannot be moved
to another board`. To move one, file it again on the other board.

## Rate limits (`anyone` boards)

A board open to any email has no moderation, so it is capped instead (`lambda/shared/feature_boards_limits.py`):
per poster per board per UTC day at most **20 new requests** and **100 +1s**; per board at most **500 new requests**
a day. Over a limit the route answers **429 `rate_limited`**. Admins are not limited, nor are boards of the other
audiences. The counters are rows `RATE#{board_id}#{sha256(email)}#{day}` / `COUNT` (the board-wide one uses `*`)
with a `ttl` two days out; a new request charges the poster and the board in one transaction. A +1 that is not
stored (the person's other +1 landed first, `409 already_supported`, or the write failed) gives its charge back, so
it does not use up the day's limit.

## Sign-in: a separate user pool

Board-only users are NOT app users. They live in their own Cognito user pool, `voc-board-user-pool-<suffix>`,
created on every deployment (`lib/stacks/core-board-auth.ts`; it also signs in
[document review](document-review.md) reviewers). With `-c emailFrom=…` it emails through SES with Email OTP;
without it, with Cognito's own sender (`no-reply@verificationemail.com`, 50 emails a day per account) and a
password-reset code as the returning person's sign-in code
([deployment.md](deployment.md#participant-email-and-the-feature-request-board--c-emailfrom)):

- **Self sign-up is opt-in** (`-c boardSelfSignUp=true`,
  [deployment.md](deployment.md#board-self-sign-up--c-boardselfsignup)). Without it the pool is admin-create
  only: app users reach the boards with their app session, and an outside person needs a board account an
  administrator created. The sign-up rule below applies to self sign-ups when the flag is on, and to an
  administrator's accounts always.
- **Sign-up rule:** an email may create a board account when ANY non-archived board would admit it, or an active
  document review link named in the sign-up does. The PreSignUp trigger (`lambda/auth/board_triggers.py`) reads two
  items of the participants table: the engagement settings' `company_domains`, and the boards' derived row
  `SETTINGS` / `board_audience` = `{company, anyone, domains, emails}` (the union over the non-archived boards;
  `company`: some board admits the company domains). Every board save, archive and delete rewrites that row, so the
  trigger never reads the boards. A review link is one more item read (`DOCSHARE#{id}` / `META` in the projects
  table). Without the row (no board saved yet) the company domains alone decide. A sign-up from a workspace's board
  page names that workspace by its slug (`ClientMetadata.board_workspace`): the trigger reads the slug's guard in
  voc-workspaces (`SLUG#{slug}` / `META`: the workspace id, and not deleted), the workspace's status, and only while
  it is `active` that workspace's own two rows (`WS#{ws}#SETTINGS` / `board_audience` and `engagement`), decided by
  the same rule, except that a workspace with no audience row admits no one. A workspace only adds to the
  deployment's boards and a review link. Everyone else is refused with `domain_not_allowed`.
- **No auto-confirm:** a new account is confirmed only by the code Cognito emails to it, so a sign-up cannot
  claim an address it does not own. Releases before 5.45.00 confirmed admitted sign-ups automatically. Such an
  account's maker may still hold a session from then (up to its 30-day refresh token) and, for an account made by
  calling Cognito's SignUp directly, a password of their own: the pool allows a password first factor, and only the
  SPA's own sign-ins use a random password set from an emailed code. `scripts/ops/board_legacy_accounts.py`
  (8.00.00, from `voc-datalake/`) lists the accounts confirmed before the day you name (`--before YYYY-MM-DD`: the
  day this deployment first ran 5.45.00 or later; Cognito keeps no other trace of how an account was confirmed) by
  their Cognito username, never the address. With `--apply` it gives each a permanent random password nobody is told
  (`AdminSetUserPassword`, so it stays confirmed), signs it out of every device (`AdminUserGlobalSignOut`) and writes
  a JSON record of the run (`--record`, no address and no password; each call is in CloudTrail too). From then on the
  account's only way in is the code the SPA emails to the address (a correct Email OTP also marks the address
  verified), which only the mailbox's owner gets. It never unconfirms, changes an attribute of or deletes an
  account: an owner signs in with the next code as usual, and their requests and supports stay. It sends no
  verification email: Cognito's verify-attribute flow needs the person's own session, and clearing `email_verified`
  instead would stop the password-reset code a deployment without `-c emailFrom` signs people in with (Cognito sends
  it only to a verified address). Dry run by default; run it once, after upgrading.
- **An `anyone` board lets any email address sign up** to the board pool (with `-c boardSelfSignUp=true`). Such an
  account can only ever reach the board routes (below), and only the boards that admit it.
- A refused sign-up appears as ONE `[ERROR] SignUpRefusedError: domain_not_allowed` line (with the runtime's
  traceback) in the `voc-board-pre-sign-up` function's logs, and as one Lambda `Errors` datapoint. That is by
  design: raising is the only way a PreSignUp trigger can refuse, and the trigger fails closed. The line names
  no address, and no VoC ops alarm watches this function, so it is not a fault to investigate.
- Sign-in is by email: Cognito sends a code (a sign-up confirmation for a new person; an Email OTP or, without
  SES, a password-reset code for a returning one), and the email also carries a link
  (`/board/login?email=…&code=…`) that completes the sign-in in the browser that asked for it. No password is
  ever shown or kept. Once read, the page drops `email` and `code` from the address. With self sign-up off, every
  address takes the returning-person step, so only an account an administrator created gets a code.
- A board share link (`/board/<slug>`) opened signed out returns to that board after sign-in, also by the emailed
  link (which carries only `email` + `code`): the slug is kept with the pending sign-in in this browser
  (localStorage `voc-board-otp`, 9 minutes, same browser only, like the code) and followed only when it is a
  well-formed slug; the board page itself says when that board does not exist or is not shared with the person. A
  workspace's board (`/board/<workspace>/<slug>`) keeps its workspace beside the slug, and a new account's sign-up
  names it (`ClientMetadata.board_workspace`), so that workspace's boards admit it.
- Why a separate pool: a board token is accepted ONLY by the board routes (`/feature-requests`, `/review`). Every
  other API route's authorizer knows the app pool alone, so a board user can never read feedback, projects,
  participants or anything else, however their token is used.

## API

Behind the board authorizer (app pool + board pool), all on the engagement Lambda (`voc-engagement-api`) under
`/feature-requests` and its `{proxy+}`. The caller is the token's verified, lower-cased `email` claim (a token from
another pool, no email or an unverified one: 403); a post's `name` is the body's `name` when given, else the token's.
Errors are `{success: false, error}`; the stable codes are `slug_taken`, `board_limit`, `status_in_use`,
`board_not_empty`, `already_supported`, `board_archived`, `board_paused` (409) and `rate_limited` (429).

**In a workspace** (the request's `X-Workspace-Id`, resolved first by every board and request route,
`shared/request_workspace.py`): the caller must be its member or a platform admin who entered it (live-checked and
audited; anyone else gets the one 404), the boards, requests, +1s and rate counters are the workspace's own (the data
model below), and a board admin is an app-pool caller who acts there as `admin` (a member admin or an entered
platform admin), never the deployment's `admins` group. Every member posts and +1s, a viewer too (posting
feedback is not editing the workspace; a board's settings, statuses and deletes stay its admins'). A board's
insights and the search count and find the workspace's own requests; its requests are enriched against its own
categories, each job's message naming the workspace, and the enrich queues its own; their raw copies are kept under
its own `ws/{ws}/raw/feature_requests/`, by its own saved `feature_requests` profile, never the deployment's. An
erasure by email reaches every workspace's board rows, each changed in its own partition ([Erasure](#erasure)). A
request that names no workspace is the deployment's.

**Promote acts in the board's workspace** (8.00.00, `shared/feature_requests_promote.py`): its `Requests: …` list,
the people it adds and the project link are that workspace's participants ([participants.md](participants.md)), and
the project must be one of the workspace's own (another workspace's project id is the one 404). Its admins (and an
entered platform admin) with edit on the project promote; an editor or a viewer gets 403. A Promote that names no
workspace acts on the deployment's requests and participants, as before.

**A workspace's public board page** names its workspace by slug in `X-Board-Workspace`, for its board-pool
visitors, who are never its members. The slug is only the key of the platform's slug guard (`SLUG#{slug}` / `META`
in voc-workspaces, the one a workspace's creation writes): its `workspace_id` is the workspace, which must be
`active`, and no membership is read (`shared/workspace_routing.py` `route_workspace_slug`,
`shared/feature_boards_access.py` `scope_in`). Each board is judged by its audience, with the workspace's own
company domains. The six reads opt in by name (`public_read`: the boards, a board, a board's requests, a request,
the insights and the search), and so do the visitor's five writes (`public_write`: a new request, a +1, the edit of
their own request, and the edit or removal of their own +1; a request's delete stays an admin's), under pause,
archive and an `anyone` board's daily caps, counted in the workspace. Every other route, a board admin's (which no
visitor is) or one added later, Promote included, is a 400 (`not_on_public_board`) there. The
workspace is the slug's alone, never `X-Workspace-Id`'s, and nothing a visitor does seeds the Sales board. A slug
that routes nowhere (unknown, a deleted guard, a workspace being deleted, a slug no workspace may have) answers
`Board not found`, exactly as a board the visitor may not use (an active workspace's listing answers, so the answers
tell at most whether a slug is an active workspace, which its pages and the sign-up show anyway). So does the header
from an app-pool caller, who keeps the member path, and beside `X-Workspace-Id` (a visitor naming one is no member:
the member path's 404).

**The page** is `/board/{workspace slug}/{board slug}`, a request open on it
`/board/{workspace slug}/{board slug}/{request id}`, and a request looked up `/board/{workspace slug}/requests/{id}`.
The SPA tells it from the deployment's `/board/{slug}/{request id}` by the shape alone: a request id (`fr_…`) has an
`_`, which no slug can (`pages/Board/boardHost.ts` `boardPlace`). `/board/login/…` is always the sign-in, so no
workspace create takes the slug `login` (8.00.00, `lambda/shared/workspace_ids.py` `RESERVED_WORKSPACE_SLUGS`); a
workspace that took it before keeps it and has no public page. One segment, `/board/{x}`, is always the deployment's board `x`, so a
workspace has no public chooser. Its calls name the workspace in `X-Board-Workspace` and its query cache is its own.
A board share link is `{frontend}/board/{workspace slug}/{board slug}`. A visitor signed in to the app is sent to the
app's own page of that board in that workspace, whose gate decides.

| Method | Path | Access | Body → answer |
|---|---|---|---|
| GET | `/feature-requests/boards` | any | `{boards: [Board], viewer, brand_name}`, by name; `brand_name` (8.00.00) is the brand of the boards' own scope (a workspace's on its public page or inside it, the deployment's otherwise, `''` when unset or unreadable), which the standalone board page `/board` titles itself with, never the browser's last-seen brand. The first call on a table that was never seeded creates the Sales board (once: see below); with zero boards the list is `[]` |
| POST | `/feature-requests/boards` | **admin** | `{name (≤ 80), template, slug?, description? (≤ 1000), audience?}` → 201 `{board}` (slug: ≤ 60 lower-case letters, digits and single hyphens, not a reserved one; from the name when absent, a taken one then gets `-` and 8 hex; an explicit taken slug is 409 `slug_taken`; at most 100 boards, else 409 `board_limit`) |
| GET | `/feature-requests/boards/{slug_or_id}` | a user of the board | `{board}` |
| PUT | `/feature-requests/boards/{slug_or_id}` | **admin** | any of `name`, `slug`, `description`, `fields`, `statuses`, `audience`, `archived`, `paused` (booleans) → `{board}`; pausing stamps `paused_at` / `paused_by`, resuming clears them; dropping a status some request is in: 409 `status_in_use` |
| DELETE | `/feature-requests/boards/{slug_or_id}[?with_requests=true]` | **admin** | `{success, done, deleted, remaining}`. Without `with_requests` (or `false` / `0`): an empty board only (409 `board_not_empty`) → `{done: true, deleted: 0, remaining: 0}`. With `true` / `1` (any case): the board and its requests, resumably (below); any other value is a 400 |
| GET | `/feature-requests?board={slug_or_id}` | a user of the board | `{requests, board, viewer: {email, name, is_admin, pool}}` (≤ 1000 of THIS board's, newest first); no `board` = the seeded board (404 once it was deleted) |
| POST | `/feature-requests` | a user of the board | `{board?, title (≤ 160), description (≤ 4000; required on sales and service boards), fields, name?}` → 201 `{request, supports}` (the reporter's +1 is created with it and carries the request values its board's +1s ask for) |
| GET | `/feature-requests/{id}` | a user of its board | `{request, supports}` (at most 2000 +1s, oldest first) |
| PUT | `/feature-requests/{id}` | reporter or admin | `{title?, description?, fields?}` (`fields` replaces all request values) → `{request}`; `board` / `board_id` in the body: 400 (a request never changes board) |
| PUT | `/feature-requests/{id}/status` | **admin** | `{status}`: one of the board's status keys → `{request}` |
| DELETE | `/feature-requests/{id}` | **admin** | the request, every support and kept enrichment → `{success: true}` |
| POST | `/feature-requests/{id}/supports` | a user of its board who does not support it yet | `{fields, name?}` → 201 `{support, request}`; one +1 per person per request (the reporter's own included, emails compared case-insensitively): a second answers 409 `already_supported` (also when two arrive at once: the +1's id is derived from the request and the email, and the write is conditional), and the board offers "Edit my +1" instead of "+1" |
| PUT, DELETE | `/feature-requests/{id}/supports/{support_id}` | its owner or admin | PUT replaces the support's fields; both → `{request}` |
| POST | `/feature-requests/{id}/promote` | **admin** with edit on the project | `{project_id}` → `{request, list, added, skipped: [{email, reason}]}` |
| GET | `/feature-requests/insights?board=&days=` | a user of the board (no `board` = every board the caller may use) | counts per board, category, status and sentiment ([Insights](#insights)) |
| POST | `/feature-requests/insights/enrich` | **admin** | queue enrichment for up to 200 requests that need it → `{success, queued, remaining}` ([Enrichment](#enrichment)) |
| GET | `/feature-requests/search?q=&board=&category=&status=&days=&limit=` | a user of the boards (a named board the caller may not use is a 404) | the matching requests as slim views ([Search](#search)) |

**Board** = `{board_id, slug, name, description, template, fields, statuses, audience, archived, paused,
request_count, share_url, created_at, updated_at}` (+ `paused_at` while paused; + `created_by`, `paused_by` and the
full audience for admins; others get `audience: {mode}`). `share_url` is `{FRONTEND_URL}/board/{slug}`, a
workspace's board's `{FRONTEND_URL}/board/{workspace slug}/{slug}`, and `''` without a front end or for a workspace
slugged `login` (one made before 8.00.00 reserved it). **Request** carries `board_id`, `status`, `fields` (values by key) and `totals` (the template's
keys) and, once enriched, `enrichment` ([Enrichment](#enrichment)). **Support** carries its values both as `fields`
and at the top level.

`fields` is checked against the board's enabled fields: an unknown or switched-off key, a missing required one or a
bad value is a 400. A client from before boards that sends the sales values at the top level of the body (no
`fields`, no `board`) still works on the seeded board.

**Deleting a board with its requests** (`DELETE …?with_requests=true`, `lambda/shared/feature_boards_delete.py`):
before the first request goes, the board is archived (unless it already is), so nothing new is posted on it while
it empties (an archived board refuses every new request and +1, admins' included). Its requests are then deleted oldest first, each with every support (and one off the board's
`request_count`), for at most **20 seconds** per call (`DELETE_BUDGET_SECONDS`, under API Gateway's 29 s cut).
When requests remain, the board is kept and the answer is `{success: true, done: false, deleted: <this call>,
remaining: <still on the board>}`: call again until `done: true`. Each call is idempotent and resumes where the last
one stopped. When none remain the board and its slug are deleted: `{success: true, done: true, deleted, remaining:
0}`. The seeded board also takes the requests filed before boards (no `board_id`). A board's requests are found
by paging the whole request index with a filter on the board, so a board whose requests are older than 1000 other
boards' still reads as non-empty. Each call logs one line, `Board deleted` or `Board emptying`, with the board id,
the counts and the admin's id (never a request's text or an email).

**The Sales board is seeded once.** The seeded board is `brd_sales` (slug `sales-feature-requests`, template
`sales`, audience `company`). Seeding writes the marker `BOARDS#SEEDED` / `META` with the board, and every board
delete writes it too (covering deployments seeded before the marker). A table with the marker is never seeded
again: deleting the last board leaves zero boards, the list is `[]`, the routes that default to the seeded board
answer 404, and the sign-up row admits nobody until an admin creates a board.

**Promote** creates (once) the list `Requests: {title}` (kind `requesters`), adds a person for every distinct
supporter's and +1's contact email (a +1's `contact_email`; a request's own contact is not promoted; origin
`feature_request`; known addresses are reused), links the list to the project, records `project_id` / `list_id` on
the request and, on a board with a `planned` status, moves it there when it was in the board's first status or
`under_review`. Contacts outside the company domains are skipped (reason `external_not_allowed`) when external
people are turned off. Promoting again reuses the list.

## Search

`GET /feature-requests/search` (`lambda/shared/feature_requests_search_routes.py`) finds requests on the boards the
caller may use, most-supported first. `q` is free text (≤ 200 characters); `board`, `category` and `status` take one
value or a comma list (≤ 20 values of ≤ 128 characters); `days` is 0–3650 (0 or absent = all time); `limit` is
1–100 (default 25); anything else is a 400. The answer is `{success, items, total, truncated}`; each item is a slim
view (`lambda/shared/feature_request_evidence.py`): never an email or a name, the description cut to 1000
characters. At most 5000 requests are read; `truncated` says more matched than were returned or the read stopped at
that bound. The same loader feeds the MCP tool `feature_requests_search` ([mcp.md](mcp.md)) and the projects' board
evidence ([project-workspace.md](project-workspace.md)).

The AI assistant's `search_feature_requests` reads this route as the signed-in person. A plan's think step reads it as
the plan's approver (8.00.00, [assistant-plan-mode.md](assistant-plan-mode.md#identity-and-permissions)): the step's
event never holds an email, so `voc-plan-step` asks Cognito for the approver's account at the call (`AdminGetUser` on
the app user pool) and sends the pool's issuer and the verified email with that one call. An approver whose account is
disabled or whose email is not verified gets no board requests in the step (the tool says the boards are unavailable);
the route's own rules then apply as for a person in the browser.

## Data model

Table `voc-feature-requests-<suffix>` (pk/sk, index `gsi1`, the Core KMS key, point-in-time recovery). Layout:
`lambda/shared/feature_boards_store.py`, `lambda/shared/feature_requests_store.py`.

| pk | sk | Item |
|---|---|---|
| `BOARD#{id}` | `META` | `brd_` + 8 hex (the seeded board: `brd_sales`), slug, name, description, template, fields, statuses, audience, archived, paused (+ paused_at, paused_by while paused; absent = not paused), request_count, created/updated; gsi1pk `BOARDS`, gsi1sk the lower-cased name |
| `SLUG#{slug}` | `BOARD` | board_id: the slug's uniqueness guard, written in one transaction with META |
| `BOARDS#SEEDED` | `META` | nothing but the key: the Sales board was seeded (no gsi1pk, never listed); never seed again |
| `FR#{id}` | `META` | title, description, status, `board_id` (absent = the seeded board), `fields`, reporter email and name, totals, `enrichment`?, project_id?, list_id?, `version` (conditional writes); gsi1pk `FRS`, gsi1sk `{created_at}#{id}` |
| `FR#{id}` | `SUP#{id}` | email, name, the +1's field values, is_reporter, created/updated. The id is `sup_` + the first 16 hex of sha256(request id, lowercased email); supports from releases before 5.54.01 keep random ids. A +1 an erasure re-keyed has no email or name, `deidentified_at`, and an id no one can rebuild without the erasure's secret ([Erasure](#erasure)); one re-keyed by an erasure of 7.09.05 or earlier keeps its random id |
| `FR#{id}` | `ENRICH#{enriched_at}#{text_sha16}` | one kept enrichment result ([Enrichment](#enrichment)): the `enrichment` map and the request id, no person data |
| `RATE#{board_id}#{hash}#{day}` | `COUNT` | `requests`, `supports` counters of an `anyone` board, `ttl` |
| `AUDIT#delete` | `feature_request#{id}` or `{iso time}#{uuid}` | one deleted request, +1 or board, written before the delete ([Deleting](#deleting)) |

The participants table holds the derived sign-up row `SETTINGS` / `board_audience` (above).

**A workspace's boards** (the routes pass the request's workspace): every row above but `AUDIT#delete` under
`WS#{ws}#` (`WS#{ws}#BOARD#{id}`, `WS#{ws}#SLUG#{slug}`, `WS#{ws}#BOARDS#SEEDED`, `WS#{ws}#FR#{id}`,
`WS#{ws}#RATE#…`), the listings `WS#{ws}#BOARDS` and `WS#{ws}#FRS`. A slug is unique within its workspace, the
Sales board is seeded by the workspace's own first member read, and the counters are the workspace's own. A
workspace's boards write their own sign-up row, voc-participants `WS#{ws}#SETTINGS` / `board_audience`, the union
over its own non-archived boards, and a `company` board there admits that workspace's own company domains. The board
pool's sign-up reads that row when the sign-up names the workspace by its slug (above). Its raw copies are under its
own `ws/{ws}/raw/feature_requests/…`.

**Requests filed before boards** (forward-only, no script): they have no `board_id` and read as the seeded Sales
board's; their customer, deal and impact stay on the reporter's support and show as the request's `fields` in the
request's detail (`GET /feature-requests/{id}`; the listing shows `fields: {}` for them). The seeded board's
`request_count` starts at the number of requests found when it is created.

## Privacy

A board holds the emails and names of the people who use it, and whatever they type into its fields (customer and
deal names, amounts, booking references, contact emails). All of it is visible to every user of that board, by
design. Nothing on a board reaches the rest of the app until an admin promotes a request; promoted people are then
ordinary participants, with the unsubscribe and erasure of [participants](participants.md#privacy). Deleting a
request deletes its supports. Rate-limit rows keep only a hash of the poster's email and expire.

## Raw copies

What people file is also kept in the raw lake, write-once (`lambda/shared/feature_requests_raw.py`, connector
`feature_requests`):

- a request on create and on every edit of its title, description or fields:
  `raw/feature_requests/{y}/{m}/{d}/<request id>/<sha16>.json` (the request's own creation day), holding the
  request id, board, title, description, field values, `reporter_email` and `reporter_name`;
- a +1 on create and on every edit: its own folder `raw/feature_requests/{y}/{m}/{d}/<support id>/<sha16>.json`
  (the support id is stable per person and request), holding its field values, name and email.

A workspace's request or +1 is kept the same way under that workspace's own
`ws/{ws}/raw/feature_requests/{y}/{m}/{d}/<id>/<sha16>.json`, by that workspace's own saved profile: the
deployment's profile opts no workspace in, and a workspace's none of the deployment's. A workspace's export copies
its `ws/{ws}/raw/`, these copies with it.

Nothing more than the row stores: no status, totals or bookkeeping, so an admin's triage writes no new version.
The copies are **opt-in**: none is written until an admin saves a `feature_requests` source profile
(Administration → Privacy & access → Source policies) that permits one; under `redact` or `summary_only` none is
written either, and an unreadable profile writes none. Opt-in because the copies hold reporters' and supporters'
emails. A failed write is logged; the request or +1 is stored all the same.

Deleting a request or a +1 (`DELETE /feature-requests/{id}`, `DELETE …/supports/{id}`, and a board deleted with its
requests) deletes its raw copies too, since 8.00.00: a board row is the workspace's artifact (TENETS.md D5), but only
`voc-retention` deletes under `raw/`, so the route first puts a sweep row in the scope's erasure job partition
(`JOB#erasure` / `RAWGONE#{time}#{random}`, a workspace's `WS#{ws}#JOB#erasure`: each folder with its row's key,
never content), then deletes the row (a sweep row that cannot be written deletes nothing; a request's +1s are queued
from the rows its delete reads after it marks the request, at most 1,000 to a sweep row, so every +1 it removes, however
many and however late it landed, is swept), then invokes the worker
(mode `board_raw_gone`, `lambda/shared/feature_requests_raw_gone.py`, `lambda/jobs/retention/board_raw_gone.py`). The
worker deletes every version in each folder up to the sweep; a row standing at its key again (a +1 given again under
its id, or a delete that failed after its sweep row) keeps the versions from its own `created_at` on, so a failed
delete loses nothing (one with no readable `created_at` leaves its folder unswept and the sweep row `pending`, logged,
for a later sweep). It then marks the sweep row `swept` and removes its folders (a +1's id may derive from its
supporter's address). An invoke that never runs is kept in the worker's failure record, and the row stays `pending`
until the next erasure by email or name of the scope, which sweeps its scopes' pending rows first (the deployment's
erasure every listed workspace's too). The `AUDIT#delete` row records the delete as before. An erasure by email
removes the copies of that person's requests and +1s that still exist ([Erasure](#erasure)). A whole-source erasure of `feature_requests` removes the copies of its scope: the
deployment's job everything under `raw/feature_requests/…`, a workspace's own job everything under its
`ws/{ws}/raw/feature_requests/…` ([source-policies.md](source-policies.md#retention-and-erasure)). Before 8.00.00 the copies
of a request or a +1 deleted before an erasure by email were never reached by it (the erasure finds a row's raw folder
through the row); since 8.00.00 they go with the delete, and a delete before 8.00.00 left its copies, which the
whole-source erasure still removes. Board requests are NOT queued into `voc-feedback`: they are
their own evidence source, with their own [enrichment](#enrichment).

## Enrichment

Board requests never enter `voc-feedback` or the review metrics. Each one gets a light enrichment of its own,
stored on its row (`lambda/shared/feature_requests_enrich.py`, prompt version `PROMPT_VERSION`):

```
enrichment: {status: 'ok' | 'failed', category, subcategory, sentiment: positive|neutral|negative|mixed,
             problem_summary (≤ 300 chars), language, model_id, prompt_version, text_sha16, enriched_at}
```

- **When.** Creating a request, and an edit that changes its title or description, async-invokes the engagement
  Lambda itself (`{"engagement_job": "enrich_feature_request", "request_id"}`); the answer to the request does not
  wait for it, and a failed invoke never fails the request (the backfill picks it up). An edit of the fields or the
  status, a +1 and an admin's triage do not re-run it: `text_sha16` (the first 16 hex of sha256 of the title and
  description) says which text was enriched.
- **What.** ONE call on the `enrichment` surface (the model the admin picked for it in Administration → AI models;
  never a hard-coded id). `model_id` is the model that answered, after any capacity fallback. The category and
  subcategory are checked against the categories config of the request's scope (Administration → Taxonomy →
  Categories, or the workspace's own); an unknown one is stored as `null`, never invented. The title is reduced to
  one line and the description is fenced as data the model is told never to obey.
- **Newer edits win.** The result is written only while the request still exists with the title and description
  that were enriched; an edit meanwhile queued its own job.
- **Failures.** A model error or an unreadable answer writes `status: 'failed'` (every value `null`).
- **History.** Every successful result is also kept, write-once, as its own row beside the request
  (`FR#{id}` / `ENRICH#{enriched_at}#{text_sha16}`), so a re-enrichment after an edit or a backfill replaces the
  row's `enrichment` without losing the earlier one (TENETS.md D1). The result and its kept version are one
  transaction (8.00.00): both land or neither does. A write that meets a concurrent change of the request is tried
  again (3 tries); one that still fails stores nothing, so the request stays stale and the next backfill enriches it
  again (the job counts it `not_kept`). A result a newer edit refused, a request being deleted, or a failed model
  call, keeps no version. Deleting a request deletes its kept versions with its +1s.
- **Backfill.** `POST /feature-requests/insights/enrich` (app admins; in a workspace, its admins) queues up to 200
  requests with no enrichment, a stale one or a failed one → `{queued, remaining}`. The route fans out: it
  async-invokes one job per batch of 10 itself (at most 20 invokes), so no job is needed to start another batch. A
  job hands on only its OWN unfinished ids when its 60 s run gets short, and only after it handled at least one of
  them, so the longest chain is the route's invoke plus 9 hand-ons: 10 invocations, below the 16 at which Lambda's
  recursive-loop detection stops a chain. Call it again for the remaining ones once the queued jobs finished. Each
  queued request is claimed first (`enrich_queued_at`, a 15-minute lease, never shown by the API): a second call, or
  a retried POST, before the jobs ran queues nothing again and counts those requests in `remaining`, so a request is
  not sent to the model twice, and a failed one is retried at most once per lease. Each enrichment is one model call
  billed to the account.

## Insights

`GET /feature-requests/insights?board=&days=` (`lambda/shared/feature_requests_insights_routes.py`) counts one
board's requests, or, without `board`, those of every board the caller may use (a board they may not use is a 404,
as everywhere). `days` is 0–3650 (0 or absent = all time) and filters on the request's `created_at`. The answer:

```
{success, board: {id, label} | null, window_days, truncated,
 totals: {requests, supporters, enriched},
 top: [{request_id, board_id, title, status, supporters, category}],   // ≤ 20, most supporters first
 by_category: [{category, requests, supporters}],                     // no enrichment = 'uncategorized'
 by_status: [{status, requests, supporters}],
 by_sentiment: [{sentiment, requests}]}                               // no enrichment = 'unknown'
```

Supporters are each request's `totals.supporters` (distinct supporter emails, the reporter included, plus each
de-identified +1). Only a successful enrichment counts (`enriched`); a failed one reads as not enriched. At most
1000 requests are read (newest first); `truncated: true` says the bound was reached. No email or name is in the
answer, and these numbers are never mixed into the review metrics.

## Erasure

An erasure by email (`POST /settings/erasure {field: 'email', …}`,
[source-policies.md](source-policies.md#retention-and-erasure)) without a source, or with the source
`feature_requests`, also reaches the boards (`lambda/jobs/retention/boards.py`): `voc-retention` scans
`voc-feature-requests` for requests whose `reporter_email` and +1s whose `email` match (case-insensitive) and, for
each row:

1. writes a tombstone `AUDIT#tombstone#feature_requests` in voc-aggregates (ids, `action: deidentified`, the legal
   basis and `deidentified_at`, never `deleted_at`: the row stays; a record written by 7.09.05 or earlier keeps its
   `deleted_at`; no content, no `ttl`), one PutItem each, before the row changes. A request's is keyed by its
   request id. A +1's is keyed by its NEW support id (step 3) and never names the old one; a workspace's +1's by its
   place too, `{ws}#{new id}`. One job's tries put the same record;
2. deletes every version under the row's raw-copy folder (`raw/feature_requests/{y}/{m}/{d}/<id>/`; a workspace's
   row's under its own `ws/{ws}/raw/feature_requests/…`, whose exports are closed first and cleared later in the
   run, since an export copies that folder);
3. **de-identifies** the row. A request: `reporter_email` / `reporter_name` are removed. A +1: its id is derived
   from the request and the email (above), so removing the email alone would leave an id anyone who knows the
   email can recompute. The worker therefore **re-keys** it (`lambda/jobs/retention/boards_rekey.py`): one
   `TransactWriteItems` puts the de-identified +1 under a new support id and deletes the old `SUP#` row (only while
   it still exists and is still the row as read: its `updated_at` unchanged). The new id is `sup_` + the first 16
   hex of HMAC-SHA256 over the request id and the old id (`erased_support_id`), keyed by the erasure's own 32-byte
   secret, kept in a voc-aggregates row of its own (`REKEY#…`) that a restart of the same erasure reuses and the
   table's TTL removes 30 days after its last use; nothing shows it. So no one can rebuild the new id from a request
   id, a job id or a time, and one job gives the same +1 the same new id in every place it re-keys it. The new row
   keeps the request, the field values, `is_reporter` and `created_at`, has no `email` / `name`, and sets
   `deidentified_at`. The request's totals are then recomputed: a de-identified +1 still counts as one supporter, so
   the +1 count does not drop. The request's title, description and fields stay: they are the board's shared
   content. The request row itself stores no support id (its own id is random).

Every workspace's board rows (`WS#{ws}#FR#…`) are matched by the same Scan and changed in their own partition: the
request's REMOVE under its own key, a +1's re-key, read and recount under the workspace's keys. A workspace's own
erasure by email (a job that names it, its admin's) walks its boards too, with no Scan: a Query of its request
listing (gsi1 `WS#{ws}#FRS`, the keys alone) a page at a time, then each request's own partition, under the same
filter; it never reaches the deployment's rows or another workspace's. Its exports, which copy its `ws/{ws}/raw/`,
are closed at the job's start, as for every job that names a workspace. A changed workspace row names its workspace
for the `workspace_lineage` pass, so that workspace's documents, personas and research results that read an erased
request are marked too; a job that names a workspace walks that workspace alone.

An erasure by name (`field: author`, 8.00.00) de-identifies the same way every request whose `reporter_name` and every +1 whose `name` is the value exactly: the deployment's job its own boards (and the migrating default's copy), a workspace's own job its own boards only.

A `list` board's audience (since 8.00.00, `lambda/jobs/retention/board_audiences.py`): an erasure by email takes the address out of every board's `audience.emails` that lists it (the deployment's erasure: every place's board, the migrating default's copies included; a workspace's own erasure: its own boards, read from their listing, keys only), and out of the scope's board sign-up row in voc-participants (`SETTINGS` / `board_audience`, a workspace's `WS#{ws}#SETTINGS`), each update conditioned on the list as read. The job's record comes first, put only if new (`AUDIT#tombstone#feature_requests` / `[{ws}#]{board id}#audience#{job}`, `field: audience.emails`, no address: a page read again writes no second one). A board's other addresses, its domains and its `updated_at` stay; a domain names no one, so a board that admits the person by domain still does. Each board changed counts in `board_items_deidentified`.

The job counts the rows in `board_items_deidentified`. Documents, personas and research results that read an
erased person's request (`input_feature_request_ids`) lose that id and are marked `erased_evidence`, like for an
erased review. On the table the worker holds `Scan`, `GetItem`, `Query` and `UpdateItem` (in its
`RetentionReadsPolicy`), `PutItem` / `DeleteItem` only on the request partitions (`FR#*` and a workspace's
`WS#<one id>#FR#*`, by `dynamodb:LeadingKeys`), for the re-key, and on the listing index one Query of
`WS#<one id>#FRS` for its keys alone, a projection required (`lib/stacks/retention-worker.ts`,
`lib/stacks/retention-board-grants.ts`). The `AUDIT#delete` record of a +1 removed before the erasure, written
before 8.00.00, still names that +1's old, address-derived id (`target.support_id`): since 8.00.00 the erasure by email
replaces it (`lambda/jobs/retention/support_audit_ids.py`). It reads the records' partition once a job (one strongly
consistent page of 100 a step, the +1 records that still name an id), and for each record whose id is the erased
address's: a tombstone first (`AUDIT#tombstone#feature_requests` / `audit#{new reference}`, `kind: delete_record_id`,
the request id, the job and its legal basis, never the old id), then the record's `target.support_id` replaced by
`target.support_ref` (the reference the re-key would give the +1, keyed by the erasure's own secret) with
`id_replaced_at` and `id_replaced_by` (the job), and the same change on a workspace's copy (`AUDIT#WS#{ws}`, its
exports closed first); counted in `audit_ids_replaced`. A workspace's own erasure replaces its own records only. It
is the one change of an audit row the audit-row guard lets through: an UpdateItem of those attributes on those two
partitions by the retention worker's role, nothing else (`lib/utils/audit-row-guard.ts` `AUDIT_ID_REPLACERS`).
**Free text** (since 8.00.00): an erasure by email takes the erased address itself out of the text people typed on
any request or +1, whoever filed it: a request's title, description and its `customer`, `deal`, `steps` and `note`
fields, a +1's `customer`, `deal` and `note`. The address, matched as a literal and case-insensitively, becomes
`[removed]`; the words around it, a name and every other address stay (`lambda/jobs/retention/board_text.py`,
`lambda/shared/erasure_redact.py`). Before the page changes, such a row gets this job's own record
(`{request id}#free#{token}`, field `free_text`: the job and its legal basis, never the text), then its raw copies are
deleted (every version, as for a contact-only match: a raw object cannot lose a word), the texts are rewritten in one
update conditioned on them as read, and the folder is swept again; the job counts the rows in `free_text_redacted`. A
row matched by its text alone is not the person's: no id tombstone, no lineage mark. A name typed in a description or
a free-text field is not searched (an erasure by name matches the name fields only): edit or delete such a request by
hand; a contact address is matched (below).

The erasure by email also matches a customer contact's address: a +1's `contact_email` and a request's
`fields.contact_email`. A row that names the address only as its contact gets this job's record, keyed by its
request and a random token (never a +1's own id, which derives from its supporter's address), and a request also its
request-id tombstone (put only if new: a later erasure never overwrites the first's; each erasure that changes a
request also leaves its own record of each field it removes, `{request id}#reporter#{token}` or
`{request id}#contact#{token}`), so the artifacts that cite it are marked as for any erased request. A contact-only
match deletes the row's raw copies (every version), the other person's submission among them (a raw object is
write-once and cannot lose one field), and removes that one field, only while it still holds the address; the row's
id and everything else stay. The raw copies go first, whatever the removal then does: they hold the version the scan
matched, which names the address. So for a +1 or a request whose contact changed since the scan the whole folder
still goes, the versions the edit wrote, which no longer name the address, included: the supporter's or reporter's
own submission is gone from the archive while the row keeps it, and the row is not counted. The contact-only record
stands for that attempt and covers those copies. A +1 whose own address and contact are both the erased one is
re-keyed without either; the contact is judged on the +1 as read again, so one whose contact changed since the scan
keeps its new contact, and one re-keyed for its own address whose contact became the address loses that too. The
re-key holds only while the +1 is as read (its `updated_at`): an edit landing between the read and the write is read
again and tried again, at most 3 times, then the job fails and an admin runs it again. The edit routes write, then
archive (a +1's edit, a request's edit), so every matched row's raw folder is swept once more after its re-key,
contact removal or de-identify, whether that change held or not (a later edit, or a delete, may have made it not
hold after an earlier edit archived). A later edit of a re-keyed +1's old id is refused (404), and a request edited
after its de-identify archives the row without its reporter. Since 8.00.00 the
two races left before are closed. (a) An edit whose write lands before the change (or its attempt) and whose archive
lands after the second sweep: every change an erasure makes to a request or a +1 stamps `erased_at` on the row, and
the route reads the row again after its archive; gone (a delete, a +1's re-key), or stamped at or after the version it
archived, it has `voc-retention` sweep that folder the same way (a sweep row of kind `late`, every version up to the
route's read). (b) A job that crashed between its change and its second sweep: before its first sweep of a matched row
the job puts a guard (a sweep row of kind `erasure`) and closes it after the second; a guard a crash leaves pending is
swept by the next erasure of the scope, the versions up to 15 minutes after the guard (the longest a worker
invocation runs), so an edit archived meanwhile goes too. Two deployment erasures never race: each holds the migration
lock from its first step to its last, retaken at every invocation, and a live run's lock never goes stale (the
worker's 15-minute timeout plus its hand-over's 40-minute `maxEventAge` stay under the lock's hour,
`lambda/jobs/retention/test/test_deployment_erasures_serial.py`).

A promote makes each supporter and each +1's contact a participant (above; a request's own contact is never
promoted). The same erasure by email, after the boards, also erases the participant the address names, in the
deployment and in every workspace ([source-policies.md](source-policies.md#retention-and-erasure)); its +1s
de-identified first, a later promote of the request finds no address to make a participant of again. A promote
already running while the erasure runs (since 8.00.00, `lambda/shared/feature_requests_promote.py`) reads each
supporter's +1s again by key right before it writes the person: a +1 the erasure re-keyed meanwhile is not promoted, and
its address is in no answer. After the add it reads them once more: a person the promote created whose +1 was re-keyed
between the two reads is erased again at once (the participant erasure's tombstone and delete record first, actor
`system`), since the erasure may have passed voc-participants just before; a person who already existed was there when
the erasure looked, and is the erasure's.
