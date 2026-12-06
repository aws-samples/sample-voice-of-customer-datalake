# Scrapers

A web scraper collects customer reviews from web pages you choose, using CSS selectors or the page's JSON-LD
review markup, on a schedule or on demand. Administrators set scrapers up on the **Data sources** page
(`/scrapers`); every signed-in user can view them and their runs. For public review sites, the
[Web Reviews](web-reviews.md) source (a managed browser) is often the easier choice.

Scrapers can:

- Extract reviews from web pages with CSS selectors or JSON-LD structured data
- Run on a schedule or manually
- Suggest CSS selectors for a page with AI (**Auto-detect**)

## Creating a Scraper

### Via the Dashboard

1. Open **Data sources** in the sidebar.
2. Click **New source**.
3. Under **A website link**, choose **Custom scraper** (JSON-LD review markup), or open **Advanced** and choose
   **Scraper with CSS selectors**.
4. Configure the extraction rules. **Auto-detect** asks the AI to suggest CSS selectors for the page.
5. Click **Save**, then **Run now** on the scraper's card to test it.

### Scraper Configuration

Web scraper configurations are stored as an array under the `webscraper_configs` key in Secrets Manager. Each entry has this shape:

```json
{
  "id": "unique_scraper_id",
  "name": "My Scraper",
  "base_url": "https://example.com/reviews",
  "urls": [],
  "frequency_minutes": 1440,
  "extraction_method": "css",
  "container_selector": ".review-item",
  "text_selector": ".review-text",
  "rating_selector": ".star-rating",
  "author_selector": ".reviewer-name",
  "date_selector": ".review-date",
  "pagination": {
    "enabled": true,
    "param": "page",
    "max_pages": 10,
    "start": 1
  }
}
```

- `base_url` is the main page to scrape; `urls` is an optional list of additional pages scraped alongside it (one per line in the editor).
- `frequency_minutes` sets the schedule. The editor offers manual only (`0`, the default for a new scraper), 15,
  30, 60, 180, 360, 720 and 1,440 minutes. A stored config without the field runs every 60 minutes.
- `enabled: false` pauses a scraper; a config without the field counts as enabled.

## Extraction Methods

### CSS Selectors

Use CSS selectors to target specific elements:

| Selector | Description |
|----------|-------------|
| `container_selector` | Parent element containing each review |
| `text_selector` | Element with the review text |
| `rating_selector` | Element with the rating value |
| `author_selector` | Element with the author name |
| `date_selector` | Element with the review date |

### JSON-LD Structured Data

Many sites include structured data in JSON-LD format. The scraper can automatically extract reviews from this data:

```json
{
  "extraction_method": "jsonld",
  "template": "review_jsonld"
}
```

## Templates

`GET /scrapers/templates` returns two templates:

| Template | Name in the UI | Description |
|----------|----------------|-------------|
| `review_jsonld` | Custom scraper | Extract reviews from JSON-LD structured data; pagination on (`page`, 10 pages) |
| `custom_css` | Scraper with CSS selectors | Your own selectors, starting from `.review` / `.review-text`; pagination off |

## AI-Assisted Configuration

**Auto-detect** in the scraper editor suggests CSS selectors (`POST /scrapers/analyze-url`, admin-only):

1. Enter the reviews page URL.
2. Click **Auto-detect**.
3. The API fetches the page and asks the model to identify the review elements. The work runs as an assist job
   on `voc-scrapers-assist`, and the editor polls until the suggestion is ready.
4. Review and adjust the suggested selectors before you save.

### With the AI assistant (administrators)

On the Scrapers page the assistant can set up connectors for you, and you stay in control: it proposes, an
approval card shows exactly what will be saved, and nothing happens until you approve. These tools are for
administrators only (the routes behind them are admin-only); for anyone else they are not offered, and a call is
refused before any card appears.

| Tool | Kind | What it does |
|---|---|---|
| `list_scrapers` | read | The configured scrapers (administrators also see selectors, pagination and labels). The assistant reads it first, so a new id is unused. |
| `list_review_site_methods` | read | What this workspace learned of each review site (the method that reads it, each method's last outcome, when the browser is re-checked; [web-reviews.md](web-reviews.md#learning-which-method-works)). The assistant reads it before proposing a review page and claims nothing the workspace has not recorded. |
| `analyze_scraper_url` | read | Calls `POST /scrapers/analyze-url` to suggest CSS selectors for a public https page, then polls `GET /scrapers/jobs/{job_id}` until the suggestion is ready. Only the model sees the suggestion. Nothing is saved. |
| `create_scraper` | write | A new web scraper, saved with `POST /scrapers`. It is saved disabled with no schedule unless you asked for one. A create never overwrites: an existing id is refused before the card, and again right before saving. |
| `update_scraper` | write | Changes fields of an existing scraper. The card reads the stored scraper and shows a before → after diff, with unchanged fields collapsed. Approving saves that merge. If the scraper changed since the card was shown, the save is refused. |
| `create_app_connector` | write | Adds an iOS (`app_reviews_ios`, App Store id) or Android (`app_reviews_android`, package name) app, or a public review page (`web_reviews`, https `url`, `max_pages` 0-100, default 10, 0 = every page; `max_reviews` 0-5000, default 0 = no limit; [web-reviews.md](web-reviews.md)), with `POST /integrations/{source}/apps`. Defaults: 500 reviews per run (apps), manual runs only. An app or page that is already configured (same name or identifier) is refused. Before the card, an app's store is checked (below). |
| `run_scraper` | write | Starts a run. This is a separate step with its own approval, offered after a create. |

The card is deterministic and contains no text written by the model. It has a fixed table of every field that will
be saved: id, name, the URLs (one per line, host in bold), method, each selector, pagination, schedule ("Off" or
"Every N minutes"), enabled, dimension defaults and tags. It ends with "Nothing is saved until you approve" and
Approve / Decline. After the save, the card shows the result with a link to the scraper (`/scrapers#scraper-<id>`),
and the Scrapers list refreshes.

Argument bounds match `_scraper_shape_error` (id pattern, ≤ 25 URLs of ≤ 2,048 characters, text fields ≤ 500,
pagination ≤ 50 pages from ≤ 10,000, schedule 0–43,200 minutes, ≤ 8 KiB per config). The stream Lambda and the SPA
both check them. URLs must also be https, with a public host name: no IP literal, no localhost and no credentials.
The route still applies `shared/url_policy` with DNS resolution. The bounds are pinned on both sides and against
`scrapers_handler.py` and the app-review manifests by
`frontend/src/assistant/approvals/scraperSchemas.lockstep.test.ts`.

**Store check for apps (5.72.00).** Before an iOS or Android connector's card, the assistant's server looks the app
up: the App Store id with Apple's Lookup API in the 40 storefronts the iOS connector reads (US first; the others
only when the US store does not have it, at most four at a time because Apple throttles the API, stopping at the
first store that has it), the package name on its Google Play page. An id counts as not existing only when every
storefront was asked and at most four of them could not be read. When the store answers that no such app exists, the
call is refused before any card, and the assistant is told to find the real id with `find_app_store_app` or to ask
you, so an invented id never becomes a connector whose every run fails. When the app is found, the card's line names
it as the store does, with its developer (e.g. "App Store: 'Example Air: Flights' by 'Example Air Group'"), so you
can check it is the right company's app. Those two values come from the app's publisher, so they are shown quoted,
on one line, without control characters and at most 60 characters long. A store that cannot be read (time-out, an
HTTP error) refuses nothing; the card then says the store could not be checked. A plan step that creates an app
connector runs the same check and fails without writing. Review web pages are not checked this way: review sites
answer automated requests with a bot challenge (HTTP 403) whether the page exists or not, so the assistant is
instead instructed to propose only a URL copied from a web search result that names the company, never one built
from a name, and to say when no page was found.

These tools are not on the global MCP server (`/mcp/global`).

**Categories first.** Before it proposes a new scraper or app connector, the assistant reads the workspace's categories (`list_categories`): they classify every review the source brings in. With none configured it asks what is being reviewed (the product or service, its customers, the feedback that matters), proposes a category set (6-10 categories with their product, a line each and 3-5 subcategories), and, once you agree, proposes `save_categories` before the source: an approval card where you edit the labels, products and subcategories before you approve, and which adds them to the workspace's categories without changing any configured one ([categories.md](categories.md#proposed-by-the-assistant-75000)). Until categories are saved, reviews are classified into generic default categories.

### Write rules

The "a create never overwrites" and "a stale update is refused" rules above are enforced by the API, not only by
the card (`lambda/shared/config_write_guard.py`, TENETS.md tenet 4). `POST /scrapers` and
`POST /integrations/{source}/apps` take two optional body fields:

| Field | Values | Effect |
|---|---|---|
| `mode` | `create` \| `update` | `create`: **409** `A scraper with id "<id>" already exists; nothing was saved. A create never overwrites.` (an app connector: also when the same `app_name` or identifier, `app_id` / `package_name` / `url`, is configured under another id; the answer names the record already stored, `The review page "<its name>" (<its url>) already exists; …` or `The app connector "<its name>" (<its app id>) already exists; …`). `update`: **404** `… does not exist; nothing was saved.` Any other value: 400 |
| `base_etag` | the record's `etag` as read (≤ 64 characters) | **409** `… changed since it was read; nothing was saved. Read it again.` when the stored record's `etag` differs |

Both absent = the upsert older clients rely on. The checks read the stored configuration before the save, and the
configurations live in a secret with no conditional write, so two writes of the same record at the same moment can
both pass (the later one wins). `GET /scrapers` and `GET /integrations/{source}/apps` add a computed
`etag` to each record (the first 16 hex characters of a SHA-256 of its canonical JSON); it is never stored, and a
record sent back with its `etag` is saved without it. The assistant's `create_scraper` / `create_app_connector`
executors send `mode: create`; `update_scraper` sends `mode: update` and the `etag` the card read; a plan step does
the same. The Sources page's app and review page form sends `mode: create` for a new one (since 7.44.01) and says the
409 in the form ("This page is already a source: <its name>"); an edit stays the upsert.

## Pagination

Configure pagination to collect reviews across multiple pages:

```json
{
  "pagination": {
    "enabled": true,
    "param": "page",
    "max_pages": 10,
    "start": 1
  }
}
```

This appends `?page=1`, `?page=2`, etc. to the URL.

## Running Scrapers

### Manual Run

Click **Run now** on a scraper's card and confirm **Fetch reviews** (admins only). The card shows the run status:
**Running...** with the pages scraped and reviews found so far, then **Completed**, **Completed with errors** or
**Failed**. A manual run clears the ingestor's cached copy of the secret first, so a scraper saved a moment ago
is found.

### Scheduled Runs

The webscraper ingestor runs every 15 minutes (`rate(15 minutes)` in `plugins/webscraper/manifest.json`). On each
tick it runs every enabled scraper whose `frequency_minutes` have passed since its last run. A scraper with
`frequency_minutes: 0` runs only manually.

## Run Status

Each run is recorded in `voc-aggregates` (`SCRAPER_RUN#<scraper id>`; `WS#{ws}#SCRAPER_RUN#<scraper id>` for a run
in a workspace, [multi-workspace.md](multi-workspace.md), since 7.00.00). The card shows the last run's date and its
pages and reviews; `GET /scrapers/{id}/status` returns the latest run, with stored errors redacted:

- **Status**: running, completed, completed with errors, or failed
- **Pages scraped**: number of pages processed
- **Reviews found**: number of reviews extracted
- **Errors**: any URL or page that failed

## API Endpoints

All routes require a signed-in (Cognito) user. "Admin" means the `admins` group.

| Method | Endpoint | Who | Description |
|--------|----------|-----|-------------|
| GET | `/scrapers` | Any user | List all scrapers |
| POST | `/scrapers` | Admin | Create/update scraper (bounded, see below); optional `mode` / `base_etag` ([write rules](#write-rules)) |
| DELETE | `/scrapers/{id}` | Admin | Delete scraper |
| GET | `/scrapers/templates` | Any user | Get available templates |
| GET | `/scrapers/connectors` | Any user | App connectors and Web Reviews pages with their `radar_brand`, selected fields only (the AI assistant's `list_scrapers` reads it; [radar.md](radar.md)) |
| GET | `/scrapers/review-methods` | Any member | The workspace's learned review-site methods, as `GET /integrations/web_reviews/methods` answers them (the AI assistant's `list_review_site_methods` reads it; [web-reviews.md](web-reviews.md#learning-which-method-works)) |
| POST | `/scrapers/{id}/run` | Admin | Trigger manual run |
| GET | `/scrapers/{id}/status` | Any user | Get latest run status |
| POST | `/scrapers/analyze-url` | Admin | AI-assisted selector detection. Answers `202 {success, job_id, status: 'pending'}`; the work runs on `voc-scrapers-assist` |
| GET | `/scrapers/jobs/{job_id}` | The starter | Poll an analyze-url job: `pending` / `running`, then `completed` with `result` or `failed` with `error` |

**In a workspace** (multi-workspace, since 7.04.00; [multi-workspace.md](multi-workspace.md)): a request that
sends `X-Workspace-Id` acts in that workspace (a non-member gets the one 404). "Admin" is then the caller's role
there (a workspace admin, or a platform admin who entered; an editor or a viewer gets 403, and the `admins` group
grants nothing), "Any user" any member. The scraper list, saves and deletes use the workspace's own config row
(`WS#{ws}#PLUGIN_CONFIG` / `webscraper` in voc-aggregates, decision 19: a scraper config holds no credential, so it
is not in SSM; the limits below hold as in the shared secret; nothing saved yet lists no scrapers), which the
webscraper's run in that workspace reads; a run invokes the webscraper with the request's resolved workspace in
`workspace_id` (never a body field) and writes and reads `WS#{ws}#SCRAPER_RUN#<scraper id>`; the connectors listing
reads the workspace's connector rows too. A scraper may name a `radar_brand` there only from the workspace's own Radar
brand list (since 7.339.00; any other key is a 400, nothing saved). Without the header, every route is as above.

The same URL prefix also serves the import routes, from a second Lambda
(`manual_import_handler.py`). Every one is **admin-only**, enforced by one middleware for the whole module,
because an import writes feedback straight into the enrichment pipeline:

| Method | Endpoint | Who | Description |
|--------|----------|-----|-------------|
| POST | `/scrapers/manual/parse` | Admin | Start an LLM parse of pasted review text |
| GET | `/scrapers/manual/parse/{job_id}` | Admin | Poll a parse job |
| POST | `/scrapers/manual/confirm` | Admin | Import the parsed reviews, once per paste (7.184.00): the job is claimed with a conditional write before anything is archived or queued, and a second confirm is 409 `paste_imported` with the first import's count and time (`imported`), or `paste_importing` while another confirm runs (a claim past 15 minutes is taken over); a confirm that fails before it writes lets its claim go, and a review the queue refused leaves the paste confirmable |
| POST | `/scrapers/manual/csv-upload` | Admin | Import CSV rows (column mapping, source profile); with `dataset_name`, `dry_run` previews and `apply_updates` confirms in-place updates of a corrected re-upload ([csv-import.md](csv-import.md)) |
| POST | `/scrapers/manual/json-upload` | Admin | Import JSON items |
| GET | `/scrapers/manual/history` | Admin | Import runs, newest first (`?limit=`, `?cursor=`); see [import-history.md](import-history.md) |
| GET | `/scrapers/manual/history/{run_id}` | Admin | One import run with its warnings and errors |

Every paste confirm, CSV upload, JSON upload (including the AI assistant's `import_reviews`) and S3
import file writes one run record; the **Import history** section of the Data sources page lists them
([import-history.md](import-history.md)).

S3 bulk import (`/s3-import/*`, `s3_import_handler.py`) is admin-only on every
route for the same reason, on either path: without `X-Workspace-Id` the deployment's admins act on the import
bucket's root folders; with it the workspace's admins act on its own `ws/{ws}/` folder (since 7.86.00); see
[data-lake-structure.md](data-lake-structure.md#s3-import-bucket).

### Who can do what

Only admins can create, edit, analyze (Auto-detect), run or delete a scraper. The
reason: a save rewrites the shared API-credentials secret, a saved scraper drives
scheduled third-party fetches plus Bedrock enrichment, and analyze-url fetches a URL
and spends a Bedrock call. Non-admins get `403` before
any secret read, URL fetch or model call. MCP tokens and agents are never admin,
whoever minted or owns them.

Every signed-in user can still read: the scraper list, templates, run status and
run history. In the UI a non-admin sees scrapers read-only: the editor opens with
every field disabled and a notice, **Save**, **Auto-detect**, **Run now** and
**Delete** are disabled with the admin-only tooltip, and the scraper entries
under **New source** are disabled. Importing data is admin-only too, because it
writes feedback content straight into the enrichment pipeline: a non-admin gets
`403` from every import route before any S3, DynamoDB, SQS or model call. In the
UI the **Paste reviews**, **JSON file**, **Spreadsheet (CSV)** and **Many files at
once (S3)** entries are disabled with the admin-only tooltip and a note; the S3
source's **File Explorer** shows a notice instead. App-review sources and sample
reviews for demos stay available to everyone.

An admin's `enabled` and `frequency_minutes` are stored as sent.

**Save limits.** Scraper configs live in the shared API-credentials secret (in a workspace, in its config row,
under the same limits), so `POST /scrapers` refuses a save with `400` when:

| Limit | Value |
|-------|-------|
| `id` | 1–64 characters: letters, digits, `_`, `-` |
| Scrapers in total (a new one) | 50 |
| Entries in `urls` | 25 |
| Length of one URL | 2,048 characters |
| `name`, `template`, any selector, `rating_attribute` | 500 characters |
| `pagination.max_pages` | 1–50 |
| `pagination.start` | 0–10,000 |
| `frequency_minutes` | 0–43,200 (30 days) |
| One scraper, serialized | 8 KiB |
| All scraper configs, serialized | 48 KiB, leaving room in the 64 KiB secret for integration credentials (the same in a workspace's row, under DynamoDB's 400 KB item) |
| Any one config list in a workspace's row (scrapers, app connectors, review pages) | 64 KiB, the shared secret's own size |

The limits apply to admins too. An edit that does not grow an already-oversized
set of configs is still allowed, so it can be repaired.

**Reserved names.** A scraper's name is its reviews' source id, and `csv_upload` and `json_upload` are the folders of
the whole-file uploads (`RESERVED_SOURCE_IDS`, `lambda/shared/source_profiles.py`). So a new scraper, or one renamed,
cannot take either name: `POST /scrapers` and `PUT /integrations/webscraper/credentials`, which saves the whole list,
both answer `400` with `The name "csv_upload" is reserved for whole-file uploads; choose another name`, and write
nothing. A scraper stored with an id under one of these names before keeps saving under it, by its id
(`lambda/shared/scraper_limits.py` `reserved_name_error`); a config with no id is refused (it is never ingested
anyway). An S3 import never takes one: its source is always `S3 - <folder>`. `asks` is reserved the same way
(`RECORD_SOURCE_IDS`: an erasure by email files its records of the asks it cleared under it), refused with `The name
"asks" is reserved for the platform's own records; choose another name`, and so is every other source the
platform's own jobs (an erasure, retention, a workspace delete) file their records under: `participant`, `memory`,
`agent_memory_person`, `workspace_projects`, `deployment_projects`, `workspace_members`, `prioritization` and
`unknown` ([source-policies.md](source-policies.md), the record sources). A scraper may not take an app's own source
either (`APP_RECORD_SOURCES`): `feature_requests` (`The name "feature_requests" is reserved for the feedback boards;
choose another name`) and `feedback_form` (`… reserved for the feedback form …`), whose tombstone partitions and raw
folders are the boards' and the form's; a source profile of either id stays the app's own. A name is judged as
ingest stores it as the items' source (`lambda/shared/ingest_schemas.py` `stored_source_platform`: NFKC, invisible
characters dropped, trimmed), so `asks` with a zero-width space, ` memory ` padded or a full-width `ａｓｋｓ` is
refused as the id it would land under. A scraper with no name takes each URL's host as its source (`urls` and
`base_url`, the host as `urlparse` gives it), judged the same way, so a new scraper with no name whose host is a
reserved id is refused too: `A scraper with no name takes its URL's host as its source, and the host "asks" is
reserved for the platform's own records; give the scraper a name`. A host with a dot can never be one; a
single-label host can. A scraper stored with that name or host before keeps saving.

## Processing Pipeline

Scraped data follows the standard processing pipeline:

1. **Extraction**: the ingestor fetches and parses the pages.
2. **Normalization**: each review is converted to the standard feedback format, and the source policy
   ([source-policies.md](source-policies.md)) is applied.
3. **Archive**: the raw item is written to the S3 raw data bucket under the scraper's source, `raw/<scraper name>/...`.
   Each scraper's reviews carry the scraper's **name** as their source (`source_platform`), not `webscraper`;
   see [source-policies.md](source-policies.md) for what that means for source profiles.
4. **Queue**: the item is sent to the SQS processing queue with its S3 reference.
5. **Enrichment and storage**: the processor adds language, sentiment, category and other fields with Comprehend
   and Bedrock, then writes the item to `voc-feedback`.

## Deduplication

Each scraped review gets a deterministic id, `scraper_<scraper id>_<hash>`, where the hash is the first 16 hex
characters of the SHA-256 of the review's URL and the first 100 characters of the review text. The same review
scraped again on another day gets the same id, so it is stored once.

## Security

Scrapers fetch URLs that users configure, so every outbound fetch is checked
against one URL policy, `voc-datalake/lambda/shared/url_policy.py`.
It ships in both the API Lambda bundle and the webscraper plugin bundle.

**The policy.** A URL is refused unless:

- its scheme is `http` or `https`;
- it carries no userinfo (`user:pass@` or `public.example@10.0.0.1`);
- it has a hostname that is not a localhost alias;
- **every** address the hostname resolves to is public unicast. Refused:
  private (RFC 1918), loopback, link-local (`169.254.0.0/16`, which includes the
  instance metadata endpoint `169.254.169.254`, and `fe80::/10`), IPv6 ULA
  (`fc00::/7`), shared/CGNAT, multicast, reserved, unspecified, and IPv4-mapped
  IPv6 forms of any of these (`::ffff:127.0.0.1`). If one record out of several
  is private, the whole name is refused.

Numeric tricks such as `http://2130706433/`, `http://0x7f000001/` or `http://127.1/`
need no string matching. The resolver turns them into the address they stand for,
and that address is what gets checked.

**Where it is enforced.**

| Path | Check |
|------|-------|
| `POST /scrapers/analyze-url` | Checks the input URL and every redirect hop. The socket is also pinned to the vetted IP at connect time. |
| `POST /scrapers` (save) | Checks `base_url` and every entry of `urls`. Any failure returns `400` with a message naming the URL that failed. |
| Webscraper ingestor (scheduled and manual runs) | Checks every URL before each request. Redirects are never followed by the HTTP library (`allow_redirects=False`). They are followed manually for at most 5 hops, and each `Location` is re-checked before it is requested. |

A URL the ingestor refuses, including a refused redirect hop, fails only that
URL. The refusal is logged and recorded in the run's **Errors**, and the rest of
the run continues. Configs saved before this check existed are covered too,
because the ingestor re-checks at fetch time.

`POST /scrapers/analyze-url` is admin-only, and the URL policy still applies to
every admin call.

Both paths pin the connection: the socket connects only to an address the policy
vetted at connect time, so a DNS answer that changes between the check and the
connect (rebinding) cannot reach a private address. The ingestor also ignores
proxy environment variables and `.netrc`, and refuses `https` → `http` redirects.

## Best Practices

1. **Respect rate limits**: Don't scrape too frequently
2. **Check robots.txt**: Ensure scraping is allowed
3. **Use specific selectors**: More specific = more reliable
4. **Test before scheduling**: Verify extraction works correctly
5. **Monitor run history**: Check for errors and adjust as needed
