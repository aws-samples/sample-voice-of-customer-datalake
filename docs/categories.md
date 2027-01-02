# Categories, Products and Access

Categories decide how every review is classified. Each category maps to the
**product** (or product area) it belongs to and the **product owners**
responsible for it: owners automatically see their categories' feedback and are
the people who act on it. Setting categories up is an essential onboarding step
(Home → "Set up your categories", then Administration → Taxonomy → Categories).

## Category configuration

Stored in `voc-aggregates` at `pk=SETTINGS#categories`, `sk=config` as
`{categories, updated_at}`; a workspace's own at `WS#{ws}#SETTINGS#categories`
(validation: `lambda/shared/category_config.py`). Each category:

| Field | Limit | Meaning |
|-------|-------|---------|
| `name` | 1-64 chars, no whitespace or `#`, not `*`, unique | The id stored on every feedback item (`category`); non-ASCII is allowed |
| `id` | optional, ≤128 chars | The editor's stable id (`cat_…`) |
| `description` | ≤500 chars | Human label / explanation; also steers the classifier prompt |
| `product` | optional, ≤120 chars | The product or area the category belongs to |
| `owners` | optional, ≤20 × `{sub, username, email}` | Product owners accountable for the category |
| `subcategories` | optional, ≤50 × `{id?, name, description}` | Finer classification within the category (names unique within it) |

At most 50 categories. `GET /settings/categories` is open to every signed-in
user (with `X-Workspace-Id`, every member); only its editors get the full
config, everyone else gets the categories they may see with each owner reduced
to `{username}`. `PUT /settings/categories` is **admin-only** (the deployment's
`admins`; inside a workspace, its admins) and validates the limits above.
`POST /settings/categories/generate` drafts categories with the model and is
**admin-only** too (inside a workspace, its admins, and the job is the workspace's): it answers 202 with an assist
job, polled at `GET /settings/jobs/{job_id}` in the same scope. Every mutating API route is classified as
admin-only or open-by-decision in `lambda/api/test/test_route_admin_gates.py`.

New feedback is classified against the current configuration by the processor
(prompt helpers in `lambda/shared/categorization.py`). With no categories saved
(the deployment, or a workspace that saved none), reviews go into the built-in
defaults: `delivery`, `customer_support`, `product_quality`, `pricing`,
`website`, `app`, `billing`, `returns`, `communication` and `other`. Changing the
configuration does not touch stored feedback: use [reprocessing](#reprocessing-existing-feedback).

### Proposed by the assistant

When you ask the AI assistant for a new data source and no categories are configured, it asks what you review and
proposes a category set first ([scrapers.md](scrapers.md), "Categories first"). Once you agree on the set it proposes
`save_categories`, an approval card. The tool is offered to the administrators of the scope you are in, like the data
source tools the rule comes before: inside a workspace its admins (your own `admin` role there; the deployment's
`admins` group grants nothing there), outside one the `admins` group. The route checks the person again at Approve.

- **The card is the editor.** It shows each proposed category (at most 10 a card) with its label, the product or area
  it belongs to and its subcategories, all editable. You can rename any of them, add or remove subcategories (at most 5 each) and leave a
  category out. Under each label it shows the stored name, the label lower-cased with `_` for spaces, as the
  categories editor makes it. Approve is held while a field is not right (a label of 1-64 characters without `#`, a
  product of at most 120, each name once) or while the card is still reading the categories configured now.
- **It adds, never replaces.** Approve sends the stored categories back as it read them, followed by the new ones,
  through the categories editor's own route (`PUT /settings/categories`): the current workspace's categories inside a
  workspace (with `X-Workspace-Id`, for its admins), the deployment's outside one. A category already configured is
  never changed, and a proposed name that is configured already is refused, both by the tool's check before the card
  and on the card. The label becomes the category's `description` (what every screen shows), and each category and
  subcategory gets a new `cat_` / `sub_` id.
- **It saves nothing when the categories changed.** If someone saved categories after the card read them, Approve
  saves nothing and tells the assistant to read them again.
- **A plan never saves categories.** `save_categories` is one of the writes only an approval card in the chat runs
  ([assistant-plan-mode.md](assistant-plan-mode.md)), because you edit the set on its card.

New reviews are classified into the saved categories. Reviews that are already stored keep their category until a
[reprocess](#reprocessing-existing-feedback).

## Category access (who sees which reviews)

One row per restricted user in `voc-aggregates`:
`pk=CATEGORY_ACCESS`, `sk=USER#{sub}`, `{categories: ['*'] | [names…], sources?, updated_by, updated_at}`.
Inside a workspace the row is the workspace's own, `pk=WS#{ws}#CATEGORY_ACCESS`, set by its admins on
the workspace's Members page; the deployment's row never applies there
([multi-workspace.md → Category access per workspace](multi-workspace.md#category-access-per-workspace)).

- **No row = all categories.**
- **Admins see everything** where they administer: outside a workspace the deployment's admins (`admins` group,
  acting as themselves); inside a workspace that workspace's admins (its `admin` role: a member admin, or a platform
  admin who entered), whatever their row there says. The `admins` group grants nothing inside a workspace: a
  deployment admin who is a viewer or editor there is held to the workspace's row (8.00.00, tenet 6;
  `shared/category_access.py` `sees_every_category`, the gate's `scope_in`). A delegated caller (an MCP credential,
  an agent, a plan step) never sees everything: it acts as its person's row.
- A category's **owners** see it even when it is not in their row.
- For a restricted user, an item whose category is outside their scope is hidden —
  including `other` and legacy/unknown categories.

The policy is pure code in `lambda/shared/category_access.py`; the gate
(`lambda/shared/category_gate.py`) reads the row once per invocation. It is
enforced on every metrics route (aggregate routes drop forbidden per-category
partitions; global totals for restricted users come from the item path),
`GET /feedback/{id}` and `/similar` (404 when forbidden, so no existence leak),
feedback-form submissions and stats, the AI assistant's `search_feedback`, and the context sampled for
research, persona and document jobs (the job captures the starting user's scope).
MCP tokens resolve as their minter, never as admin.

**Restricted totals agree and say when they are partial.** For a caller whose
only restriction is categories (every source), `/metrics/categories` and the
`/metrics/summary` totals both sum the visible categories' pre-computed
`METRIC#daily_category#<name>` counters — the same rows, so the two totals match
exactly for any window, all time included. Summary sentiment and urgency (which
no per-category counter keeps) and every route under a source rule come from
the item walk, which pushes the caller's scope into each day's query
(`shared/category_scope_query.py`) so its cap counts only visible reviews. An
explicit source grant also admits a scraper named outside the id format by its
name's key (`docs/source-policies.md` → Web scrapers), so it is pushed down as one
`IN` of the granted ids plus every stored source name that keys to one, read from the
scope's `METRIC#daily_source#<name>` counters (keys only, once a minute per warm
Lambda). A source first stored inside that minute is left out of the walk until the
next read; a grant of more than 100 such names, or a failed read, is not pushed down
and the cap counts every source's rows of the caller's categories. The
aggregate routes (summary, categories, sentiment, sources, personas, dimensions,
`/feedback/entities`) read slim rows with a cap of 100,000 rows per request and per
import day, the `/feedback/problems` capacity; the list routes (`/feedback`,
`/feedback/search`) keep 5,000. A walk that still stops early answers
`is_partial: true` with `partial_reason` and, when some day was read in full,
`scanned_through` (the oldest day read in full). The reason is `'time_budget'`
when the 20 s walk budget ran out and `'row_cap'` when a row cap cut a day; the
cut day itself is never claimed, so `scanned_through` is the day walked just
before it.

**The "Other" row.** `/metrics/categories` lists `other` — every review no
configured category claims: no category, the classifier's `other` fallback, or a
category since removed from the configuration — whenever it is non-zero and the
caller may see it, so the rows add up to the `/metrics/summary` total.
`shared/other_category.py` holds the rule:

- Unrestricted, counter path: `other` = `METRIC#daily_total` minus the configured
  categories' counters over the window (the aggregator writes one
  `METRIC#daily_category#<stored category>` row per review beside the total, but
  the partitions of removed categories cannot be listed without a scan).
- Restricted: only the partitions the grant names. `other` (and a removed
  category) appear only when granted by name; a restricted user without `other`
  never gets the row.
- Item path (a source rule or filter): items are tallied the same way.
- `category=other` on `/feedback`, `/feedback/urgent`, `/feedback/search` and
  `/metrics/sentiment` selects exactly those reviews, so the row opens its list.
  A removed category's own name still works as a filter.
- The SPA labels the row "Other" (translated; a configured `other` category's own
  name wins), paints it in the neutral colour and lists it last — on the
  Categories breakdown (where it stays visible while the list is collapsed and
  is not counted as a category) and on the Dashboard's top-categories chart.

To fold removed categories back into the taxonomy, run
[reprocessing](#reprocessing-existing-feedback).

| Method | Path | Who | Description |
|--------|------|-----|-------------|
| GET | `/feedback/access` | any signed-in user | The caller's scope: `{all: bool, categories: [names], sources_all, sources, source_rule, sources_denied}` (source half: [source-policies.md](source-policies.md)) |
| GET | `/users/{username}/category-access` | admin | A user's row (`['*']` when none), with `owned_categories` |
| PUT | `/users/{username}/category-access` | admin | Body `{categories: ['*'] \| [names], sources?: ['*'] \| [ids] \| null}` (sources: [source-policies.md](source-policies.md)). Names must be configured (the built-in defaults when none are) |

With `X-Workspace-Id` the two user routes act on the workspace's row, for its admins acting as
themselves and for its members only (404 otherwise), against its own categories and sources.

Raw S3 data cannot be filtered by category, so the Data Explorer is admin-only.

### Category names stay hidden too

A restricted user never sees another category's reviews, counts **or name**. Beyond the
routes above, text that names a category is filtered for them by `shared/scope_names.py` (ids and display labels,
plus subcategory names, matched case-insensitively on word boundaries; details in
[memory.md → Category access](memory.md#category-access)):

| Where | What a restricted user gets |
|---|---|
| `GET /settings/categories`, the assistant's `list_categories`, MCP `feedback_list_categories` | Only their categories |
| Memory: `GET /memory`, `POST /memory/retrieve` (assistant recall, `search_memory`, MCP, plan and agent steps), conflict check, review queue | No memory tagged with, or naming, another category |
| `GET /settings/company-context` (Company page, the assistant's company brief and `get_company_context`, MCP) | Without the vision paragraphs and objectives that name another category |
| `GET /settings/resolved-problems` (Problem Analysis, the assistant's `get_resolved_problems`) | Only problems under their categories |
| Research, documents, personas, the morning brief (grounding) | Memories and company context filtered the same way, as the job's starter |
| The assistant's system prompt | A rule to name and count only the categories they can see, never how many the workspace has |

Admins and unrestricted users are unaffected.

### With the AI assistant (administrators)

On Administration → Privacy & access → Users (`/admin/access/users`) the assistant can administer users for you, and you stay in control: it
proposes, an approval card shows exactly what will be saved, and nothing changes until you
approve. Every one of these tools is admin-only — a non-admin's assistant never has them, and
the `/users/*` routes they end in are `require_admin` anyway.

| Tool | Kind | What it does |
|---|---|---|
| `list_users` | read | Every user with email, name, role groups, status and enabled state (never a user's Cognito `sub` or flags). The assistant reads it first and identifies people by email; it never guesses a username. |
| `get_user_access` | read | One user's category and source grant, as `GET /users/{username}/category-access` returns it. |
| `create_user` | write | A new account with `POST /users`: email, role (`admins` or `users`, always stated — never defaulted), optional first and last name. Cognito emails the temporary password; nothing else is created. A duplicate email is refused before the card and again right before saving. |
| `create_users` | write | Several new accounts in ONE approval (up to 25, e.g. a list the admin pasted or attached as a CSV or spreadsheet): the card lists every person with their role. Every email is checked first — one already registered refuses the whole card — then they are created in order with `POST /users`; the first failure stops the rest and the result names who was created and who was not. |
| `update_user` | write | Name, role or enabled state of an existing user, shown as a before → after diff. Applied in that order (`PUT /users/{u}`, `/group`, `/enable` or `/disable`) and stopped at the first failure, reporting what was applied. The assistant cannot change the signed-in administrator's own role or enabled state; if the user changed since the card was shown, the save is refused. |
| `set_user_access` | write | The grant above, with `PUT /users/{u}/category-access`: `["*"]` or configured category names; sources omitted (unchanged), `null` (default rule), `["*"]` or configured profile ids. Refused for administrators (they always see everything) and for an unconfigured name; refused on approve if the grant changed since the card was shown. |

Not available through the assistant, on purpose: deleting a user, password resets and the user
flags (fallback owner, memory reviewer, way of working). Use the person's editor on
Administration → Privacy & access → Users. `get_user_access` and `set_user_access` act on the
access rows of the workspace you are in (its admins'; the deployment's outside one), and none of
these tools is on the global MCP server (`/mcp/global`).

## Filtering by several values

The read routes (`/feedback`, `/feedback/urgent`, `/feedback/search`, `/feedback/entities`,
`/feedback/problems` and every `/metrics/*` view) take one value or a comma-separated list for
`source`, `category`, `subcategory`, `sentiment` and `usefulness`. A list means **any** of its
values; different filters combine with AND (`source=web,app&sentiment=negative` = negative reviews
from either source). One value means exactly what it always meant. Ported from PR #429
(@aws-bryan); the code is `lambda/shared/item_facets.py`, used through `ItemFilters`.

The same routes, and `PUT /feedback/{id}/category|dimensions`, take an optional `X-Workspace-Id` header: with it they
read (and edit) only that workspace's feedback and counters, for its members (the one 404 otherwise; an edit needs the
editor or admin role there); without it they read the deployment ([Multi-workspace](multi-workspace.md#request-flow)).
The categories configuration, the restricted sources and each person's category access row those reads and edits
check are the request's workspace's own: a workspace that saved none classifies into the built-in default
categories, restricts no source and restricts nobody
([Multi-workspace](multi-workspace.md#per-workspace-configuration)).

| Parameter | Values |
|---|---|
| `source` | Source ids. Pushed down to DynamoDB as `=` (one) or `IN` (several) |
| `category` | Category names; `other` is the "Other" row (every review no configured category claims) |
| `subcategory` | Subcategory ids |
| `sentiment` | `positive`, `neutral`, `negative`, `mixed`; anything else is a 400 |
| `usefulness` | `low`, `medium`, `high` (the stored band, [data-quality.md](data-quality.md)) and `unrated`, the explicit value for a review without a band. A band never matches an unscored review |

A list holds at most 50 values of at most 128 characters; past that, or with an unknown sentiment
or band, the route answers 400. The caller's [category and source access](#category-access-who-sees-which-reviews)
is applied after these filters, so a list that names a hidden category or source only drops it:
it never widens what the caller sees. `/feedback/problems` keeps `category` and `subcategory` for
its own tree (a review with no category is `uncategorized` there).

The Dashboard, Categories and Problem Analysis pages keep these filters in the URL under the same
keys (`/categories?category=delivery,other&usefulness=high`), through one shared model
(`frontend/src/api/feedbackFacets.ts`), so a filtered page is a shareable link. The Categories list
sends every selection to the server, so its counts and pages are exact; nothing is refined in the
browser. A filtered Dashboard window with no reviews says so and offers **Clear filters** instead
of the "no feedback yet" state.

## A date range

Since 8.00.00 the Categories page takes a date range in its URL, `/categories?from=YYYY-MM-DD&to=YYYY-MM-DD` (both real
days, `from` not after `to`, `to` today at the latest). A link opens the page over that range instead of the header's
time range: the morning brief's release watch card (**Open in Categories**, its `window_from` / `window_to` facts) and
each category of a release watch row (docs/decisions-and-release-watch.md). The page says so above its filters, with
**Clear the range** to go back to the header's range (`frontend/src/pages/Categories/urlDateRange.ts`).

The range is sent as the API's window ending on its last day: `days` (the range's length) and `until=<to>`
(`lambda/shared/window_end.py`). The routes the page reads take it: `/feedback`, `/feedback/urgent`,
`/feedback/search`, `/feedback/entities`, `/metrics/categories` and `/metrics/sentiment`. Every day walk starts on
`until`, every counter window ends on it, and an index read past it (a category's, the urgency index, a channel's) is
filtered down to it. It applies to the import date: with `date_basis=review`, or on any other route, `until` is a 400
(a review written in the range can be imported after it, past the walk's start), never a window quietly ending today.

## Review date windows

Every route and job that takes `date_basis` (the read routes above, the persona, research and document generation,
the wizards' live count) windows by the day a review was **processed** by default (`imported`), or by the day the
customer **wrote** it (`review`: `source_created_at`; a review without a usable one counts on its processed day).
Since 8.00.00 a review window reads its own days from the review-date index (`gsi6-by-review-date`,
[data-lake-structure.md](data-lake-structure.md#feedback-table-indexes)), so a 30-day window no longer reads every
review imported in those 30 days: a big import of years-old reviews costs it nothing. Until the scope's
backfill mark exists (the upgrade step, `scripts/retention/backfill_review_dates.py`), and for an all-time window,
the read walks the processing days and keeps the reviews written in the window, as before: the answer is the same,
only the read is longer. A metrics read that narrows its rows (a source, channel, urgent or list-facet filter, or a
caller restricted to some categories or sources) walks the processing days too, with the filter pushed down to
DynamoDB, since the index's keys carry nothing to filter on. The index read fetches each day's rows under the
request's walk budget, so a large window stops with `is_partial` instead of running past API Gateway's limit. A review whose source date is after its processing day (a source's clock ahead of ours) sits
on its processing day in the index, so both reads find it. A category-filtered generation keeps its category partitions, and a channel filter its channel index; the
category reprocess (below) keeps its resumable walk of the processing days.

## Review types

The Categories page filters by review type with the same pills as Problem Analysis
([problem-analysis.md → Review types](problem-analysis.md#review-types)): **Problems only**,
**All types**, then one pill per type with its count in the window, and a line saying how many
reviews are not typed yet. Here the default is **every type** (no pill pressed), and
**Clear filters** unpresses every pill. While Problems only shows or no pill is pressed, a click
on a type selects only that type; later clicks add or remove pills. The type filter narrows the
list and every breakdown card, like the other filters.

- URL: `types=feature_request` or `types=bug,praise` (absent or `all` = every type). An old link
  with `dims=feedback_type:<value>` (the select the pills replaced) opens as that one pill.
- Server: the pills go out inside `dims` as `feedback_type:a|b|~unset`, after any configured
  dimension pairs. Untyped reviews (`~unset`) always stay in view, so while few reviews are typed
  a type choice changes little; classify them in Administration → Taxonomy → Dimensions.
- The counts come from the unfiltered window (`/feedback/entities` → `dimensions.feedback_type`,
  untyped = the window total minus the typed reviews), so they do not change as you pick pills.

## Correcting a review's category

`PUT /feedback/{id}/category` with body `{category, subcategory?}` — from the
Feedback detail "Change category" control, or from the AI assistant's
`set_feedback_category` tool after the user approves the card. `{id}` is the
feedback id.

- The caller must be able to see the item's current category **and** the new one;
  otherwise 404.
- The new category must exist in the configuration (400); a subcategory must
  belong to it when the category lists subcategories (400).
- The update is conditional and in place: `category`, `subcategory`,
  `gsi2pk=CATEGORY#{new}` (keys and `gsi2sk` unchanged), `category_source='manual'`
  and `category_override={previous_category, previous_subcategory, by_sub, by_username, at}`.
  A concurrent change returns 409. The aggregator's MODIFY path moves the counters.

The review as it was is kept under `silver/` (a workspace's under `ws/{ws}/silver/`) before the update lands.
Served by its own Lambda, `voc-feedback-edit-api` (also `PUT /feedback/{id}/dimensions`), whose role holds only
GetItem/Query/UpdateItem on the feedback table (no Put or Delete), GetItem/Query on aggregates plus the cache-version
bump, and the write-once put of that previous version. The only other feedback edit reachable from the browser is the
admin-only Data Explorer's `PUT /data-explorer/feedback`.

## Reprocessing existing feedback

When the categories change, an admin can re-categorise what is already stored
(Administration → Taxonomy → Categories → "Reprocess existing feedback").
Inside a workspace its admins do the same for that workspace on its
Workspace settings page, beside its categories: the routes below with `X-Workspace-Id`
start, show and cancel the workspace's own job (one at a time per workspace), which
replays only that workspace's reviews with its own categories and dimensions
([multi-workspace](multi-workspace.md)). Administration's panel stays
the deployment's.
Every mode also rates each review's usefulness band, which backfills reviews stored
before the band existed ([data quality](data-quality.md#backfill-optional-field-not-rated)).

| Method | Path | Description |
|--------|------|-------------|
| POST | `/settings/categories/reprocess` | Start: `{mode: 'processed'\|'raw'\|'dimensions', include_manual?: false, sources?, categories?, days \| date_from/date_to, date_basis?}` (the slice, below) → 202 `{job}`; or `{resume: <job_id>}` to continue a partial job; 400 for a malformed slice, 404 / 409 for a resume that is unknown / not partial or resumed already; 409 while a job is queued/running |
| GET | `/settings/categories/reprocess` | Latest job (`{job: Job \| null}`) |
| POST | `/settings/categories/reprocess/{job_id}/cancel` | Cancel |

Modes:

- **`processed`** — re-classify `category`/`subcategory` from the stored
  (translated) text with the current configuration. One small model call per review.
- **`raw`** — reload the original from `s3_raw_uri` and re-run the full enrichment
  (language, translation, sentiment, one full model call). Costlier; use it when the
  enrichment itself should be redone.
- **`dimensions`** — re-infer the AI-sourced dimensions only (one small model call);
  values set by the source, its profile or a person are kept.

### Reprocessing a slice

A job replays a slice of the stored reviews (TENETS.md D3), never more:

| Field | Meaning |
|---|---|
| `sources` | Up to 50 source ids (`source_platform`). Matched on each item's `source_platform`, not on its partition (an item stored before 8.00.00 with a brand name is under `SOURCE#{brand_name}` until the feedback re-key copies it; a moved original is skipped, its copy reprocessed), so the worker still scans the table and skips the other sources; the job counts only what it reprocesses. Absent = every source. The panel offers the scope's known sources (its profiles and counted sources), which `GET /settings/categories/reprocess` answers beside the latest job as `sources` (8.00.00; `null` when they cannot be read, and the panel says so), under the reprocess route's own gate, so a platform admin who entered a workspace gets them as its admins do. |
| `categories` | Up to 50 STORED category names, including ones no longer configured (the usual reason to reprocess). Absent = every category. |
| `days` | The platform window, 0 = all time. |
| `date_from` / `date_to` | `YYYY-MM-DD`, inclusive; either end may be left open. Mutually exclusive with `days` (400 when both). |
| `date_basis` | `processed` (default: the item's `date`, when it was processed) or `review` (`source_created_at`, when the customer wrote it; a review without one uses its processed date, like every review-basis read). |

Reviews outside the slice are read past and not counted. A job that reaches the per-job
ceiling (50,000 reviews, `MAX_REPROCESS_ITEMS`) ends `partial` with a `resume_from` cursor
(the last review it finished). A job that the model check refuses after its first review (no allowlisted model
usable) also ends `partial` with a cursor; one refused at its first review ends `failed`.
`POST /settings/categories/reprocess {resume: <job_id>}`
starts a new job with the same mode, `include_manual` and slice at that cursor, so it
never restarts from the top. The new job carries `resumed_from`, the partial one
`resumed_by`, and a partial job is resumed by one job at a time: a resumer that fails or is cancelled
hands it back (its `resumed_by` is removed), so it can be resumed again. Administration → Taxonomy → Categories shows the
slice, and a **Resume** button on a partial job.

### What a reprocess records

- **The previous version.** Before each in-place update, the review as it was is kept
  under `silver/{source}/{feedback_id}/` in the raw bucket (`keep_silver_version`, reason
  `reprocess`, actor the admin who started the job); see
  [data lake structure](data-lake-structure.md). A review the job leaves unchanged keeps no copy; one whose version
  cannot be written is counted `failed` and left as it was (8.00.00); one whose update a manual correction won keeps
  the copy as the job read it.
- **How the review was re-derived.** The update stamps `pipeline_version`,
  `enrichment_mode` (`reprocess_processed` / `reprocess_raw` / `reprocess_dimensions`),
  `enriched_at` and `llm_metadata` with the model that ANSWERED the re-classification (after a
  capacity fallback it differs from `requested_model`) and the prompt version, plus
  `updated_by {sub, kind: 'admin'}`, `updated_at` and `change_reason: 'reprocess'`. A
  band-only update (the usefulness backfill) carries the change stamps but no new provenance.
- **The configuration it derived with.** The job row's `config` holds `config_version` (a workspace's job: its
  own workspace's counter),
  `categories_sha16` (the first 16 hex of the categories config's sha256), the enrichment
  model id and the prompt version. A hand-over that derives with another configuration keeps
  the first and sets `config_changed` with `last_config`.
- **What raw mode could not replay.** `raw_fallback` counts the reviews with no readable
  archived raw item, replayed from their stored text instead, and `raw_fallback_sources`
  names their sources. CSV and JSON uploads, pasted imports and the S3 import archive whole
  files rather than one raw item per review, so their reviews always fall back; a
  summary-only source's stored text is its summary.
- **Summary-only sources.** Raw mode never writes `normalized_text` or
  `direct_customer_quote` back on a summary-only review (it removes them), matching what the
  processor stores for such a source ([source policies](source-policies.md)).
- **The source's PII policy today, only when it is stricter (8.00.00).** Raw mode runs each review under the
  stricter of the policy it was stored under (`pii_policy`; none = `allow`) and its source's policy today, in the
  review's own scope (a workspace's review: its workspace's profiles). A replay never loosens a review: one stored
  under `redact` whose source allows personal data today stays `redact`, and its archived raw item is redacted
  before the model reads it. When today's policy is stricter, the review's stored texts are re-policed through the
  ingestion path's redaction (`original_text`, `title`, `source_url` and `metadata` redacted, `author` removed; under
  `summary_only` only derived fields kept and `original_text` the summary), `pii_policy` is set, and the Silver
  version kept before the update holds the stricter texts and its earlier derived texts redacted, naming them under
  `redacted` (`lambda/jobs/category_reprocess/pii_replay.py`). The archived raw item itself is write-once and stays
  as it was. A review whose profile cannot be read, or whose name and address check fails, is counted `failed` and
  left as it was. Processed and dimensions modes rewrite no text and read no policy.
- **What it changed, item by item (8.00.00).** Each review the job rewrote is recorded once its
  update landed (`lambda/shared/reprocess_changes.py`): its id, its source and, per changed field,
  the value before and after. Only the labels a reprocess derives keep their values (category,
  subcategory, sentiment and its score, urgency, persona archetype, language, the usefulness band,
  the dimensions, review type, impact area); a field holding the review's own words (its translated
  text, summary, quote, root cause) is named as changed and never copied, so the comparison holds
  nothing an erasure must find beyond the review's id, which its tombstone keeps too. Index keys,
  stamps, provenance and the model's metadata are not compared. The first 200 reviews are listed,
  every one is counted (`total`, `truncated`), each value cut to 120 characters, and the listing stops
  earlier once its entries reach about 300 KB (long labels), so the row stays under DynamoDB's item limit. It is stored beside
  the job, `CHANGES#{job_id}` in its partition, written at each checkpoint and at the end of each
  invocation (best effort: a failed write is logged and counted, `ReprocessChangesNotKept`, never
  the job's failure). Its admins read it with
  `GET /settings/categories/reprocess/{job_id}/changes` (`{job_id, items, total, kept_limit,
  truncated}`; 404 for an id that is no job of the scope), and the job's progress opens it under
  "What changed".

The scope's counters can be rebuilt beside the panel, "Rebuild the counters", which shares the
reprocess job's lock: [processing pipeline](processing-pipeline.md#rebuilding-aggregates-from-administration).

Reviews corrected by a person (`category_source='manual'`) are skipped unless
`include_manual` is set. Items are always updated in place — never deleted, never
replaced — and stamped `category_source='reprocess'`, `category_reprocessed_at`.

The work runs in the `voc-category-reprocess` worker (VocProcessingStack, 15-minute
timeout, no async retry). The deployment's job scans `voc-feedback` page by page; a
workspace's job queries that workspace's day partitions of `gsi1-by-date`
(`WS#{ws}#DATE#{day}`) from the day before it was created. The worker checkpoints counters
and its cursor on the job row (`pk=JOB#category_reprocess`, a workspace's
`WS#{ws}#JOB#category_reprocess`; `sk=rp_<12 hex>`) every page, honours cancel
between pages, stops a workspace's job once the workspace is not active, and
re-invokes itself before it runs out of time. Its end is pushed to the starter on
the `jobs` channel ([realtime.md](realtime.md)). Job fields:
`job_id, status (queued|running|completed|partial|failed|cancelled), mode, days, include_manual,
scanned, updated, unchanged, skipped_manual, failed, raw_fallback, raw_fallback_sources,
sources?, categories?, date_from?, date_to?, date_basis, started_by, created_at, updated_at,
stopped_at_ceiling, resumable, resumed_from?, resumed_by?, config, config_changed,
finished_at?, error?`. `GET /settings/categories/reprocess` also names `resumable_job_id`
when a failed or cancelled resumer handed its partial job back.

The worker's role: Scan/GetItem/UpdateItem on feedback and Query of one workspace's day
partitions, GetItem/UpdateItem on aggregates (the settings API creates the job rows; the
comparison row is written by UpdateItem, so it needs no other grant),
read on `raw/*` and `ws/{ws}/raw/*`, the write-once put on `silver/*` and
`ws/{ws}/silver/*` (the kept versions), a workspace's status and creation time in
voc-workspaces and a Query of its `WORKSPACES` listing (the hourly re-enrich pass's fan-out), the allowlisted Claude
models, Comprehend (DetectSentiment, DetectDominantLanguage, and DetectPiiEntities for the raw mode's PII replay),
Translate, KMS, the `jobs` publish policy, invoke on itself only, and (8.00.00) the re-enrich pass's Query and
DeleteItem of the pending registry's rows, `ENRICH_PENDING` and one workspace id's `WS#{ws}#ENRICH_PENDING`, held to
those partitions by `dynamodb:LeadingKeys` (`lib/stacks/category-reprocess-worker.ts` `grantPendingEnrichment`). The settings Lambda receives its name as `CATEGORY_REPROCESS_FUNCTION`
and may invoke exactly that function.

## Never delete

Category changes, corrections and reprocessing only ever update existing items in place, keeping the previous
version under `silver/`. Feedback, aggregates, projects and raw data have no expiry, and with `protectData` (the
default) they are kept when the stacks are deleted. Only `voc-retention` deletes customer data, for a configured
retention period or an erasure ([source-policies.md](source-policies.md)). See
[Deployment → Data Retention](deployment.md#data-retention-nothing-is-deleted-while-the-platform-runs).
