# Mobile App Reviews Plugins

Two plugins collect customer reviews of your apps from the Apple App Store and Google Play. An administrator adds
each app on the **Data sources** page; the plugins then fetch new reviews on the app's schedule or on demand and
send them through the normal processing pipeline. Neither store needs an API key.

## Overview

The mobile app reviews feature consists of two separate plugins:

| Plugin | Folder | Source | Identifier |
|--------|--------|--------|------------|
| iOS App Reviews | `plugins/app_reviews_ios/` | Apple App Store | `app_reviews_ios` |
| Android App Reviews | `plugins/app_reviews_android/` | Google Play Store | `app_reviews_android` |

Each plugin is independent: its own Lambda, role, schedule, secret namespace, watermarks and circuit breaker. If one
platform has issues, the other keeps running.

## Plugin Structure

Each handler subclasses `AppReviewsIngestor` (`plugins/_shared/app_reviews_utils.py`), which subclasses
`BaseIngestor` (`_shared/base_ingestor.py`) and holds the shared pipeline: frequency checks, watermarks, the
storefront health report and the time-budgeted parts. Config parsing lives in `_shared/app_reviews_config.py`, the
health report in `_shared/app_reviews_health.py`, the parts in `_shared/app_reviews_parts.py`.

```
plugins/
├── app_reviews_ios/
│   ├── manifest.json
│   └── ingestor/
│       ├── handler.py          # IOSAppReviewsIngestor (subclasses AppReviewsIngestor)
│       ├── itunes_client.py    # Apple App Store RSS feed client
│       ├── countries.py        # iOS storefront country codes
│       └── models.py           # App config (IOSAppConfig dataclass)
│
└── app_reviews_android/
    ├── manifest.json
    └── ingestor/
        ├── handler.py          # AndroidAppReviewsIngestor (subclasses AppReviewsIngestor)
        ├── play_client.py      # Google Play Store scraper client
        ├── countries.py        # Play Store country codes
        └── models.py           # App config (AndroidAppConfig dataclass)
```

Both plugins follow the same conventions as the `webscraper` plugin:
- `manifest.json` at the plugin root drives CDK infrastructure and frontend UI
- All Python code lives under `ingestor/` for correct Lambda bundling
- Lambda bundling copies the plugin's `ingestor/` code, `plugins/_shared/` and `lambda/shared/`
  (`bundlePluginCode` in `lib/stacks/ingestion-stack.ts`)

The manifests set a `rate(30 minutes)` schedule, 1,024 MB, and a timeout of 900 s (iOS) or 600 s (Android).

## Data Sources Page UI

Both plugins appear as cards on the **Data sources** page (`/scrapers`), rendered from their manifests. Add an
app with **New source** → **An app** → **iPhone app (App Store)** or **Android app (Google Play)**, or open the
plugin's card. **Each plugin supports multiple apps**: add, edit and delete apps from the **Configured Apps**
list. The list goes through the `/integrations/{source}/apps` routes (`lambda/api/integrations_handler.py`): any
signed-in user reads it, admins write it (a workspace's admins inside a workspace). It is stored as the JSON array
`<plugin>_configs`: in the deployment's shared Secrets Manager secret, or, inside a workspace, in that workspace's
config row `WS#{ws}#PLUGIN_CONFIG` / `<plugin>` ([multi-workspace.md](multi-workspace.md)).

A save is refused (400) when `app_name` is blank, contains `#`, or is longer than 256 characters once `_iOS` /
`_Android` is added and the name is normalised (`lambda/shared/source_platforms.py`), because the reviews would
then have no valid source name. An app entry may also name a Radar brand (`radar_brand`); its reviews then go to
Radar, not to your own feedback ([radar.md](radar.md)).

### iOS Plugin Settings

| Field | Key | Type | Default | Description |
|-------|-----|------|---------|-------------|
| App Name | `app_name` | text | none | Logical app name (required) |
| App Store ID | `app_id` | text | none | Apple App Store numeric ID (required), for example `1234567890` |
| Review Sort Order | `sort_by` | select | `most_recent` | `most_recent` (the only option, see [Sort Order](#sort-order)) |
| Max Reviews Per Run | `max_reviews_per_run` | text | `500` | Max reviews to collect per run |
| Run Frequency | `frequency_minutes` | select | the plugin's top-level value | See below |

### Android Plugin Settings

| Field | Key | Type | Default | Description |
|-------|-----|------|---------|-------------|
| App Name | `app_name` | text | none | Logical app name (required) |
| Package Name | `package_name` | text | none | Android package name (required), for example `com.example.air` |
| Review Language | `lang` | text | `en` | Optional (Android): the language whose reviews are read, for example `ko` or `pt-br` |
| Store Country | `country` | text | `us` | Optional (Android): the store country, for example `kr` |
| Review Sort Order | `sort_by` | select | `newest` | `newest` or `rating` |
| Max Reviews Per Run | `max_reviews_per_run` | text | `500` | Max reviews to collect per run |
| Run Frequency | `frequency_minutes` | select | the plugin's top-level value | See below |

With `lang` or `country` set, the Android plugin reads that one locale, for example `ko` / `kr` for a Korean app,
because Google Play filters reviews by language. A missing half defaults to `en` (language) or `us` (country). The
apps route stores them trimmed and lower-cased (`pt_BR` as `pt-br`), drops a blank one, and refuses anything that is
not a language code (two or three letters, optionally a region) or a two-letter country code with a 400.

### Run Frequency Options

Both plugins offer the same frequency options via a select dropdown. **Each app connector's own
Run Frequency is honoured**: the ingestor's EventBridge rule ticks every 30 minutes, and on each
scheduled tick an app runs only when its own `frequency_minutes` has elapsed since its
`{app_name}_last_run` (`0` = manual runs only). An app connector saved without one falls back to
the plugin's top-level `frequency_minutes`. The deployment's shared secret is seeded with `1440` (daily) from the
manifests' `secrets` block; where no top-level value is stored (or it is not a number), the ingestor uses the same
`1440` (`DEFAULT_FREQUENCY_MINUTES`, `plugins/_shared/app_reviews_utils.py`). The same holds for
**Review Sort Order** (`sort_by`): the app connector's value wins over the top-level one. "Run now" always runs,
whatever the frequency, and can name one app (`app_id` in the body of `POST /sources/{source}/run`).

| Value | Label |
|-------|-------|
| `0` | Manual only |
| `15` | Every 15 minutes |
| `30` | Every 30 minutes |
| `60` | Every hour |
| `180` | Every 3 hours |
| `360` | Every 6 hours |
| `720` | Every 12 hours |
| `1440` | Daily |

### Sort Order

**iOS options:**
- `most_recent`: fetch the newest reviews first (the default and only option)

There is no "most critical" sort: Apple's customer-reviews RSS feed answers HTTP 500 for
`sortby=mostcritical`. Any other stored value, such as an old `most_critical`, falls back to `most_recent`
(`rss_sort_segment` in `itunes_client.py`). Filter by rating after ingestion instead.

**Android options:**
- `newest`: fetch the newest reviews first (default, recommended)
- `rating`: fetch by relevance (maps to `Sort.MOST_RELEVANT`; the form labels it "By Rating")

### Storefronts Per Run

- **iOS** reads every storefront in `countries.py` (40) on every run, in shuffled order. Each App Store
  storefront serves its own reviews, so each one adds coverage.
- **Android** reads one locale per run: the app's `lang` / `country` when set, otherwise English (`en`) in one
  storefront picked at random from `countries.py`. Google Play serves largely the same reviews in every country,
  so more countries would only fetch duplicates. The client pages through the reviews until it has
  `max_reviews_per_run`.

### Credentials Storage

In the deployment's shared secret every key is namespaced by plugin ID (for example `app_reviews_ios_configs`,
`app_reviews_android_frequency_minutes`), so plugins cannot overwrite each other's values.
`BaseIngestor._load_secrets()` returns only the plugin's own keys with the prefix stripped
(`_shared/plugin_secrets.py`). A run in a workspace reads that workspace's own SSM parameter and config row of the
plugin instead.

## How Global Collection Works

### Strategy

For each configured app, the plugin:

1. Picks the storefronts to read (above), shuffled so that a run short of time does not always miss the same ones
2. Fetches the most recent reviews from each storefront
3. Merges the reviews into one set keyed by composite ID, so a review shown in several storefronts counts once
4. Sorts by date, newest first
5. Keeps the newest `max_reviews_per_run`
6. Filters out reviews older than the watermark (scheduled runs only)
7. Yields each review to the base ingestor pipeline

### iOS Collection

The iOS plugin reads Apple's undocumented iTunes RSS endpoint through a session of `app-store-web-scraper`:

```
https://itunes.apple.com/{country}/rss/customerreviews/page={page}/id={app_id}/sortby=mostrecent/json
```

- The plugin pages through the feed itself (`_collect_pages` in `itunes_client.py`), not with the library's
  `AppStoreEntry.reviews()`: that method stops at the first empty page, and Apple sometimes returns an empty page in
  the middle of a populated feed. The plugin skips an empty or failed page and stops after 3 in a row.
- Up to 10 pages of about 50 reviews = 500 reviews per country, and at most `max_reviews_per_run`
- The library's session gives connection pooling, rate-limit delays (500 ms + 200 ms jitter) and retry backoff
  (3 retries, factor 2, max 10 s)
- No authentication required
- Each review carries `id`, `date`, `user_name`, `rating`, `title` and `review`. The RSS feed carries no developer
  responses, so `developer_response` is always empty for iOS.
- Best effort: a page that answers an HTTP error is skipped with a warning; a connection error (after the retries)
  ends that country with what it collected so far

```python
from itunes_client import create_session, fetch_reviews_for_country

session = create_session()  # delay 0.5 s, jitter 0.2 s, 3 retries
fetch = fetch_reviews_for_country(app_id="1234567890", country="ch", session=session, limit=500)
for review in fetch.reviews:
    print(review["id"], review["date"], review["rating"], review["title"])
```

### Android Collection

The Android plugin uses `google-play-scraper`:

```python
from google_play_scraper import Sort, reviews

result, continuation_token = reviews(
    "com.example.air",
    lang="en",
    country="ch",
    sort=Sort.NEWEST,
    count=200,
)
```

- Pages with the library's continuation token, 200 reviews per request (at most 200 requests), until
  `max_reviews_per_run` is reached or the reviews run out
- Supports `Sort.NEWEST` and `Sort.MOST_RELEVANT`
- Country and language parameters filter by storefront
- No authentication required
- Reads `reviewId`, `content`, `score`, `at`, `userName`, `replyContent`, `repliedAt`, `reviewCreatedVersion`,
  `thumbsUpCount`
- An error keeps the reviews collected before it

### Deduplication

Each review gets a stable composite ID:

- iOS: `ios_{app_id}_{review_id}` (Apple provides a unique review ID in the RSS feed)
- Android: `android_{package_name}_{review_id}` (Google provides a unique review ID)

The same review appearing in multiple country storefronts gets the same ID and is deduplicated during the merge
step. A review sent again by a later run is skipped by the processor, which deduplicates by review ID.

## Watermark Strategy

Each plugin uses the existing `BaseIngestor` watermark mechanism with keys scoped per app (and per workspace for a
run in one):

| Watermark Key | Value | Purpose |
|---------------|-------|---------|
| `{app_name}_last_published_at` | ISO 8601 timestamp | Newest review timestamp from last successful run |
| `{app_name}_last_run` | ISO 8601 timestamp | When the last collection ran |
| `{app_name}_last_count` | integer (as text) | Reviews fetched from every storefront last run (before the watermark filter); a drop to 0 is warned |

### Incremental Logic

1. On a scheduled run, check `{app_name}_last_run` against the app's `frequency_minutes` (the app
   connector's own value, else the plugin's top-level one; `0` = manual runs only); skip if not due yet
2. Load the watermark `{app_name}_last_published_at`. A manual run ("Run now") skips the frequency check and the
   watermark filter, so it can backfill after `max_reviews_per_run` was raised
3. Collect and deduplicate reviews across countries (each storefront's outcome is tallied, see Error Handling)
4. Compare the candidate count with `{app_name}_last_count`, warn on a drop to 0, store the new count
5. Skip reviews with date ≤ watermark
6. Yield remaining reviews to the pipeline
7. Update watermark to the newest review date from this run
8. Update `{app_name}_last_run` to current time

### Long runs continue in parts

One iOS app walks 40 storefronts (90-110 s), so a run over ten apps (a "Run all" on the Data
sources page, or a scheduled tick where many apps are due) would pass the ingestor's 15-minute
Lambda timeout (Android: 10 minutes). A run therefore checks its remaining time before each app
(`plugins/_shared/app_reviews_parts.py`). When less than the reserve is left (at least 240 s, or 1.5× the slowest
app of this invocation), it stops, sends what it collected, and starts a new invocation of its **own** function
asynchronously with the apps still to do and the totals so far. Every invocation (a "part") runs at least one app,
so N apps take at most N parts; ten iOS apps take two.

Inside one app, the collection also checks the time before each storefront and between pages: it stops while
120 s plus 0.05 s per review it would send are still left. The reviews it got are sent, but none of the app's
dated watermarks move. When the app is not the part's first, it is handed to the next part, which runs it first.
When it is the part's first, its `{app_name}_last_run` is written so it keeps to its frequency. The run row gets
`<app>: collection stopped before the time limit after <n> of <total> storefronts; ...`, and the metric
`AppReviewsCollectionStopped` (dimension `app`) counts it.

**The backfill cursor (8.00.00).** A collection cut short also stores where it stopped, as the app's
`{app_name}_backfill` watermark (`plugins/_shared/backfill_cursor.py`): on iOS the storefronts it had not read to
their end, in its order, and the RSS page of the first; on Android the locale, the Google Play continuation token of
the next page and how many reviews of `max_reviews_per_run` are still due. The app's next collection, in the run's
next part or its next due run, goes on from there instead of from its newest, so an app whose collection never fits
its part still gets its older pages, a pass at a time; the collection that reads to the end of the pass clears the
cursor, and the next run starts a new pass from the newest. A pass moves `{app_name}_last_published_at` to the newest
date its first collection sent, never to one a later part read (a storefront read days earlier may have newer reviews
dated before it, which they would pass). A manual Run now reads from the newest whatever the cursor says; its end
clears a stored cursor, and its own cut leaves one. The cursor is a watermark like the others: written once the run's
items were sent, and a workspace's kept in its own rows, listed in its directory. The run row then says `...; its next
due run goes on from where it stopped`.

- **Run row** (`SOURCE_RUN#<plugin>`; `WS#{ws}#SOURCE_RUN#<plugin>` for a run in a workspace, whose every part
  carries its `workspace_id`, [multi-workspace.md](multi-workspace.md)): unchanged contract. It stays `running` while parts follow
  each other, `items_found` is the running total over every part, `started_at` is the first part's,
  and only the last part writes `completed` with every part's warnings as `errors` (at most 20). A part that
  raises writes `error` (earlier parts' warnings kept); a part that cannot start the next one
  writes `error` with `<n> apps not run: the next part could not start (<type>)` and counts
  `AppReviewsPartErrors`; a later part skipped by an open circuit breaker or given a malformed continuation event
  writes `error` (`RunPartRefused`).
- **Sequential, not one invocation per app**: the stores see the same request rate as before and
  only one invocation writes the run row at a time.
- A **manual** run keeps its `execution_id` in every part (frequency and watermark filters stay
  skipped); a **scheduled** run's parts carry none, so each remaining app still gets its due check.
  A run of a single app (`app_id`) never needs a second part.
- An app whose connector was removed or renamed while the run was going is dropped from later parts.
- **IAM**: each app-review ingestor role may `lambda:InvokeFunction` exactly its own function, by name, as every
  scheduled ingestor's role may (the scheduled tick's per-workspace fan-out uses the same grant,
  `lib/stacks/ingestion-roles.ts`, [multi-workspace.md](multi-workspace.md)); an unscheduled ingestor gets no invoke
  grant.
- A scheduled chain that runs longer than the 30-minute schedule tick (about 18 iOS apps due at
  once) can overlap the next tick for an app it has not reached yet. That app is then fetched by both
  chains, and the processor deduplicates by review id.

### Tradeoffs

- The iTunes RSS endpoint (iOS) returns max 10 pages × 50 reviews = 500 reviews per country. For most apps this covers recent reviews well. Very high-volume apps in a single country may miss some reviews between runs.
- The Play Store scraper (Android) reads one locale, up to `max_reviews_per_run` reviews, within the Lambda timeout.
- Watermarks are best-effort. If a review's date is backdated by the store, it may be missed.

## Output Format

Each yielded review follows the VoC pipeline's expected schema. Both platforms also stamp `radar_brand_key` when
the app entry names a Radar brand, and archive the review as the store returned it with the raw item
(`_shared/raw_source.py`); that copy is never queued.

### iOS Output

```python
{
    "id": "ios_1234567890_12345678",
    "channel": "app_review_ios",
    "text": "Great app!\n\nLove the new features",  # title + "\n\n" + body
    "title": "Great app!",
    "rating": 5,
    "created_at": "2026-03-06T14:30:00+00:00",
    "url": "https://apps.apple.com/app/id1234567890",
    "author": "HappyUser123",
    "brand_handles_matched": ["Example Air"],
    "source_platform_override": "Example Air_iOS",  # {app_name}_iOS
    "app_name": "Example Air",
    "app_identifier": "1234567890",
    "country": "us",
    "developer_response": None,  # the RSS feed carries none
}
```

### Android Output

```python
{
    "id": "android_com.example.air_abc123",
    "channel": "app_review_android",
    "text": "Love the new features",
    "title": "",
    "rating": 5,
    "created_at": "2026-03-06T14:30:00+00:00",
    "url": "https://play.google.com/store/apps/details?id=com.example.air",
    "author": "HappyUser123",
    "brand_handles_matched": ["Example Air"],
    "source_platform_override": "Example Air_Android",  # {app_name}_Android
    "app_name": "Example Air",
    "app_identifier": "com.example.air",
    "country": "us",
    "app_version": "24.3.1",  # reviewCreatedVersion
    "developer_response": "Thanks!",
    "developer_response_date": "2026-03-07T10:00:00+00:00",
    "thumbs_up_count": 3,
}
```

The `source_platform_override` field makes `BaseIngestor.normalize_item()` use the app-specific name as the item's
source (`source_platform`, also the S3 partition, `raw/{source}/…` or `ws/{ws}/raw/{source}/…`) instead of the
plugin ID. `brand_handles_matched` holds the deployment's `brandName` (CDK context, default `MyBrand`) for a
deployment-wide run; a run in a workspace holds the workspace's own brand (Workspace settings → Brand), or none when it
set none (8.00.00; the brand is never part of the item's key:
[data-lake-structure.md](data-lake-structure.md#the-feedback-key-and-its-re-key-80000)).

## Supported Countries

### iOS Storefronts (40 countries)

US, GB, DE, FR, JP, AU, CA, IT, ES, NL, BR, MX, IN, KR, SE, NO, DK, FI, CH, AT, BE, PT, PL, CZ, RU, TR, SA, AE, ZA, SG, HK, TW, TH, MY, PH, ID, VN, CO, CL, AR

### Play Store Countries (20 countries, one picked per run)

US, GB, DE, FR, JP, AU, CA, IT, ES, NL, BR, MX, IN, KR, SE, RU, TR, SA, ZA, SG

To read one specific Android locale, set the app entry's `lang` and `country`.

## Error Handling

- One country failing does not stop other countries (warning logged, empty list returned)
- All errors are logged with structured context (app name, country, error type)
- **Every app's storefronts are summarised** after each collection, so a failure is visible in
  Administration → System → Logs without AWS access:
  - INFO `iOS <app> (<id>): <n> storefronts with reviews, <n> empty, <n> failed, <n> reviews`
    (structured `storefront_summary`: `app`, `app_identifier`, `storefronts_with_reviews`,
    `storefronts_empty`, `storefronts_failed`, `reviews`);
  - WARNING `... <failed> of <total> storefronts failed - HTTP 403 x12 (gb, us, ...); MaxRetryError(ConnectTimeoutError) x1 (kr)`
    when any storefront failed (at most 10 countries named per cause). A storefront has **failed** when it
    returned no reviews AND its first page answered an error (iOS `AppStoreError`, i.e. an HTTP status) or a
    connection error ended it (urllib3, after the session's retries); an empty storefront is not a failure.
    Android counts its one locale (`<lang>-<country>`) the same way. Causes are an HTTP status or an exception
    type, never a URL;
  - WARNING `<platform> <app>: no reviews from any storefront (the previous run fetched N)` when an app
    that had reviews last run (watermark `{app_name}_last_count`) gets none now; typically the store is
    blocking or failing requests, or the app id changed.
- A manual run ("Run now") also records those problems in its run row's `errors` (shown on the Data
  sources page), one short line per app: `<app>: 3 storefronts failed (HTTP 403 x3)`,
  `<app>: no reviews from any storefront (previous run: 40)`, `<app>: collection failed (<ExceptionType>)`,
  and (since 8.00.00) one line per stored connector the run skipped because its store id fails the run's check
  (`iOS app connector <app> skipped: app_id is not a numeric App Store id`, once per run, in its first part; a
  Run now of one app lists only that app's).
  The run still completes. A scheduled run writes the same lines to its own row in the aggregates table, kept a
  day: deployment-wide `SCHEDULED_RUN#<plugin>` / `<started_at>#<run id>` (not shown on the page), in a workspace
  (since 8.00.00) `WS#{ws}#SCHEDULED_RUN#<plugin>`, which `GET /sources/status` answers there as each source's
  `scheduled_run` (its status, times, count and `errors`; a workspace's admins read no system log). Each part
  that hands over ends its row `handed_off`. Deployment-wide, the WARNING lines are the record an admin reads.
- The platform circuit breaker (`_shared/circuit_breaker.py`) trips after 5 failures within 15 minutes. A
  trip stops only its own runs: a deployment-wide trip the deployment-wide runs, a trip in a workspace that
  workspace's; none disables the plugin's schedule, which fans the tick out to every workspace. Enabling the
  source or `POST /sources/{source}/reset` closes it.
- Audit events are emitted at each lifecycle stage via `_shared/audit.py` (`plugin.invoked`, `plugin.completed`, `plugin.failed`, `message.ingested`)
- Metrics are emitted per app: `iOS_{app_name}_Reviews`, `Android_{app_name}_Reviews`, and `*_Errors` when a
  collection raises

## Dependencies

### iOS: `app-store-web-scraper`

- Session with connection pooling via `urllib3.PoolManager`
- Configurable rate-limit delays with jitter to avoid Apple throttling
- Retry logic with exponential backoff
- The plugin uses only the session; it reads and parses the RSS pages itself

### Android: `google-play-scraper`

- No external dependencies
- Supports `Sort.NEWEST` and `Sort.MOST_RELEVANT`
- Country and language parameters for storefront filtering

### Lambda Layer Requirements

Both packages are in the ingestion Lambda layer (`lambda/layers/ingestion-deps/requirements.txt`):

```
app-store-web-scraper>=0.2.0
google-play-scraper>=1.4.0
```

Neither package needs native C extensions, so neither needs an ARM64-specific build.

## Setup & Deployment

1. Both plugins are enabled in `pluginStatus` in `voc-datalake/cdk.context.json` (excerpt):

```json
{
  "pluginStatus": {
    "webscraper": true,
    "app_reviews_ios": true,
    "app_reviews_android": true
  }
}
```

2. Deploy (from the repository root; `deploy:infra` ends with the API stage refresh, see
   [deployment.md](deployment.md)):

```bash
npm run generate:config
npm run deploy:infra
```

3. Inside a workspace, a workspace admin first enables the plugin on the **Workspace settings** page
   ([multi-workspace.md](multi-workspace.md)).

4. On the **Data sources** page, add one or more apps (App Name, Package Name / App Store ID).

5. Turn the schedule on with the toggle in the plugin's settings (open its card).

## Assumptions & Limitations

- **Multiple apps per plugin**: each plugin supports several app configurations, managed from the **Configured Apps** list on the Data sources page and persisted as a JSON array via the `/integrations/{source}/apps` endpoints.
- **Secrets and sources**: `_shared/plugin_secrets.py` returns only the plugin's own `<plugin_id>_*` secret namespace and raises a configuration error when it is empty. `source_platform` is validated by pattern in `lambda/shared/ingest_schemas.py` (no `#`, at most 256 characters), so a new app needs no source list.
- **Unofficial APIs**: Both plugins use unofficial/public endpoints. These can change without notice. The circuit breaker trips if endpoints break.
- **Rate limiting**: Apple and Google may rate-limit aggressive scraping. `app-store-web-scraper`'s session adds delays with jitter. For Google, one locale per run keeps the request volume low.
- **iOS review depth**: Max 500 reviews per country (10 pages × 50). High-volume apps may miss reviews between runs if the schedule is too infrequent.
- **No authentication**: Neither source requires API keys. The plugins use public endpoints only.
- **Review language**: Reviews are returned in their original language. The VoC processing pipeline handles translation via Amazon Translate.
- **Developer responses**: Google Play returns them when present (`developer_response`, `developer_response_date`). Apple's RSS feed does not, so iOS reviews never carry one.
