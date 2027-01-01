# Radar: other brands, kept apart from your own feedback

Radar monitors other brands, such as competitors, partners or the market. For each brand it shows:

- what their customers love and hate;
- their news (releases, product announcements, promotions, partnerships and company news), from web search, Exa and the brand's own feeds, with the sources cited;
- how they compare with you, per category of your own taxonomy.

Radar data appears only on the **Radar** page (`/radar`), in the morning brief's Radar cards, through the assistant's `get_radar` tool and through the MCP tool `radar_read` ([mcp.md](mcp.md)). It never reaches your dashboards, metrics, search, agents, research or memory.

## Turning it on

Two steps, both in the app: list the brands, then point review sources at them. The assistant can do both for you ("set up Radar for Acme").

1. **List the brands** in **Administration → Sources → Radar** (`/admin/sources/radar`; admins reach it from the **Configure** link in the Radar page header, or from **Set up Radar** while no brand is tracked). Under **Brands tracked**, fill in **Add a brand**: the brand name and, optionally, its own website domains (at most 10, for example its site and blog; the news scan searches them), its **language** and its **feed URLs** (below), then **Save brands**. At most 25 brands.
   - **Language** (`language`): the language the brand publishes in, one of `en`, `pl`, `cs`, `sk`, `de`, `fr`, `es`, `it`, `pt`, `nl`, `sv`, `da`, `fi`, `no`, `hu`, `ro`, or empty for **auto**. Auto takes it from the first domain's top-level domain (`.pl` → Polish, `.cz` → Czech, `.sk` → Slovak, `.de` / `.at` / `.ch` → German, `.fr`, `.es`, `.it`, `.pt` / `.br` → Portuguese, `.nl`, `.se` → Swedish, `.dk` → Danish, `.fi`, `.no`, `.hu`, `.ro`), else English (`effective_language` in `GET /radar/brands`). The scan searches in that language and in English.
   - **Feed URLs** (`feed_urls`): at most 3 RSS 2.0 or Atom 1.0 feeds of the brand's news, each an `https` URL of at most 500 characters with a public host name (no credentials, no `#fragment`, no IP address). Only their shape is checked when saved; they are fetched at scan time only.
   - **Search terms** (`search_terms`) and **exclude terms** (`exclude_terms`), see [Search terms](#search-terms): at most 8 each, one per line, each 1-60 characters (no double quote, not starting with `-`).
   - A brand's key is its name folded to a slug (`Acme Corp` -> `acme-corp`), so the name needs at least one Latin letter or digit. Names that differ only in case or punctuation fold to the same key and are one brand.
   - Removing a brand stops its scans and hides it from the page; its stored reviews and releases are kept (re-adding it shows them again). In a workspace a brand one of its saved sources still names cannot be removed: the save says which sources (see "In a workspace" below).
2. **Mark its review sources.** On the **Data sources** page (`/scrapers`), tick **Radar source: reviews of another brand** and choose the brand on the source that collects its reviews: a custom scraper, a Web Reviews page, an iOS / Android app connector, or a CSV / JSON upload (pick the brand in the upload dialog). The source saves `radar_brand: <brand key>`. With no brand yet, the checkbox links back to **Administration → Sources → Radar**.
3. **Run that source.** Every new review from it goes to Radar under that brand, never to your dashboards.
4. **News** comes from the news scan over the brand list. It runs automatically on the scan cadence (checked daily), or now with **Scan now**: on the **Radar** page under the header (admins, once a brand is tracked) or in **Administration → Sources → Radar**. You can also ask the AI assistant to "scan now" or "look for news" (`run_radar_scan`, one approval card). The first scan looks back 90 days.

The source's own profile still applies as for any other source: PII policy (`redact` is recommended for another brand's customers) and restriction.

- Radar items are reached by `voc-retention` like our own: a source's retention period and every erasure (by author, email, item id, CSV row id, or a whole Radar-routed source) delete the matching `voc-radar` review rows, their dedupe markers and their raw archives, each with a tombstone ([source-policies.md](source-policies.md#retention-and-erasure)). The brand's daily counters are left as they are: they hold counts, no content.
- An erasure by email also takes the person off the Radar settings they saved (`updated_by`) and the latest scan they started (`requested_by`), in every scope ([source-policies.md](source-policies.md#retention-and-erasure), "Radar's savers and requesters").

Nothing runs and nothing costs until a brand is listed (or a legacy profile names one).

### Legacy: Radar brands on source profiles

Before the brand list, a source profile became a Radar source with **Radar source: tracks another brand** (`radar_brand`, `radar_domains` on the profile). Those profiles keep working: every brand a profile names is merged into the list by key (`origin: 'profile'` in `GET /radar/brands`, shown as "Source profile" under **Brands tracked**), its reviews keep routing to it, and the scan covers it. A profile brand that is also listed keeps the list's name and gains the profile's domains; loading one is not an unsaved change, and the next **Save brands** (after a real edit) writes it into the list. A **restricted** legacy profile still hides its brand from users who have not been granted that source. Source policies no longer offer the checkbox; a profile that already names a brand shows it read-only.

## In a workspace

Radar is each workspace's ([multi-workspace.md](multi-workspace.md)). Inside a workspace (`X-Workspace-Id`; with
`workspacesNative` on, the web app always enters one) the Radar page, the brand list and the settings are that
workspace's: its admins add the brands to track, choose the cadence and start a scan, and every member reads what its
scans found. Nothing of another workspace, nor of the deployment's Radar, is shown. Each workspace's scan has its own
schedule check, lock and brand states.

**Exa.** Each workspace has its own Exa key: its admins store and remove it inside the workspace, and only its scans
use it. The deployment's key is set outside any workspace and only the deployment's scan uses it; a workspace never
reads, sets or removes it. Without a key of its own a workspace's scans use web search and the brands' feeds. See
[Exa](#news-web-search-exa-and-the-brands-feeds) below.

**Review sources.** A workspace's source profiles cannot name a Radar brand (a 400; the brand list is the source of
truth). Its scrapers, app connectors, review pages and uploads may name a brand of the workspace's own list:
- The processor resolves the key against that list and stores the review under `WS#{ws}#RADAR…`. Each partition is
  named in the workspace's owner list, so the workspace's delete removes it. An erasure of a person (the deployment's
  by email, or the workspace's own job) and a retention window reach its reviews, their markers and raw copies.
- A key the workspace does not list (another workspace's, the deployment's, or one listed nowhere) is refused at the
  save with a 400.
- The brand list cannot drop a brand one of the workspace's saved scrapers, app connectors or review pages still
  names: the save is a 409 naming them (remove the brand from each source first; renaming a brand changes its key).
  Since 8.00.00 a source saved naming a brand at the moment another admin drops it cannot pass both: the brand-list
  save first writes a guard row (`WS#{ws}#RADAR_BRAND_GUARD` / `GUARD`, the list's brand keys: since the PR #606
  review, cdk-08, a partition of its own, so the Radar API holds no write that could replace a source's list; a guard
  written before, `WS#{ws}#PLUGIN_CONFIG` / `#RADAR_BRANDS`, stays in force, checked by every source save, until the
  next brand-list save writes the new row and marks the old one `moved_at` in the same transaction), in one
  transaction with a check of each saved source's `updated_at` as it read it, and reads the
  partition again for a source's first list saved meanwhile; a source save checks in its own transaction that the
  guard still holds every brand it names. The loser of the race is a 409 (`lambda/shared/radar_brand_guard.py`,
  `lambda/shared/plugin_configs.py`). The guard is written before the list, so a fault between the two leaves the
  dropped brands refused to sources until the list is saved again (failing closed). The deployment's list has no such
  check, by design: its sources live in the shared secret, which the Radar API does not read.

## How Radar data stays out of your numbers

The brand of a review is decided at ingestion:

- **Stamped sources.** A scraper (`webscraper_configs[].radar_brand`), a Web Reviews target or app connector (`<plugin>_configs[].radar_brand`) or a CSV upload (`radar_brand` in the `POST /scrapers/manual/csv-upload` body) names a brand key. The save routes accept only a key (`^[a-z0-9][a-z0-9_-]{0,63}$`; blank = an ordinary source; anything else is a 400). The ingestor stamps every queue message with `radar_brand_key` (`IngestMessage.radar_brand_key`, same pattern). Only server-built producers set it; the public feedback form and manual paste never do.
- **The processor** (`lambda/processor/handler.py`, `lambda/shared/radar_routing.py`) resolves a stamped key against the effective brands (the list, read from `voc-radar` at most once a minute per container and once more on a miss, then the legacy profile brands). A stamped key wins over the source profile.
- **Legacy profiles.** An unstamped message whose source profile names a brand (`radar_brand`) goes to that brand.

A Radar review goes through the same enrichment as your own: language, translation, sentiment, category and the PII policy. It is then written **only** to the `voc-radar` table, never to `voc-feedback`, so the aggregator, the dashboards, the metrics routes, search, agents and MCP never see it.

- **Fail-closed reads.** If the source profiles or the brand list cannot be read, the processor stores nothing, anywhere, and SQS retries the message. A stamped key that no brand has (`UnknownRadarBrandError`) and a malformed key (refused by the queue schema) are retried too and then land in the processing DLQ: never in `voc-feedback`. Re-add the brand and redrive the DLQ to recover them.
- **Never stored pending.** A Radar review that still owes its name and address check or its enrichment (a Comprehend or Bedrock outage) is not stored: neither the owed check nor the re-enrich pass reads `voc-radar`, so it would stay pattern-redacted or unenriched for good. SQS retries it, its last delivery leaves it in the processing DLQ (`RadarPendingRefused`), and a redrive once the outage is over stores it enriched (8.00.00).
- **One transaction per review.** The review, a dedupe marker and its daily counters are written together. A redelivered message never double-counts.

Table layout (`lambda/shared/radar_store.py`, `lambda/shared/radar_releases.py`):

`{day}` is the day the review was **written** (its `source_created_at`, else the import day), so a backfill of another brand's review history keeps its real trend instead of piling onto the import day.

| pk | sk | What |
|---|---|---|
| `RADAR#{brand}#ITEMS#{YYYY-MM}` | `{day}#{feedback_id}` | enriched review |
| `RADARID#{brand}` | `{feedback_id}` | dedupe marker |
| `RADARTEXT#{brand}` | `{day}#{sha256 of the text}` | content marker (8.00.00): the first stored copy of a review's written day and text counts, a later copy does not; `feedback_id` of the copy that counted |
| `RADAR#{brand}#{metric}` | `{day}` | daily counter (`daily_total` with `sentiment_sum`, `daily_sentiment#…`, `daily_category#…`, `category_sentiment#…#…`) |
| `RELEASE#{brand}` | `{first_date}#{id}` | news record (`kind`, `found_via`) |
| `RADARSCAN` | `LOCK` / `LAST` | scan lock / latest scan outcome |
| `RADARSCAN#{brand}` | `STATE` | when the brand was last scanned (`last_scan_at`), where its query plan resumes (`query_cursor`) and the day each of its searches last ran (`since_by_step`: `<language>:<type>` such as `pl:features`, `own_domains`, `exa`) |
| `SETTINGS#radar` | `config` | the scan settings (Administration → Sources → Radar) |
| `SETTINGS#radar` | `brands` | the brand list `{brands: [{label, domains, language?, feed_urls?, search_terms?, exclude_terms?}], updated_at, updated_by}` (`lambda/shared/radar_brands.py`, `radar_brand_fields.py`, `radar_brand_terms.py`) |
| `WS#{ws}#RADAR_OWNED` | `{partition}` | a workspace's list of the per-brand partitions it wrote (its hard delete reads it) |

Inside a workspace every key above carries the workspace's prefix, `WS#{ws}#` (`lambda/shared/radar_keys.py`), and
`SETTINGS#radar` also holds the workspace's own `version` row.

The `voc-radar` table is in VocCoreStack: on demand, KMS, point-in-time recovery, retained on replacement, and protected by `-c protectData` (on by default) like the other data tables.

### Rebuilding the counters

The counters only ever go up with a stored review: an erasure that deletes a review (`voc-retention`'s `radar` phase)
leaves its counts behind. `voc-datalake/scripts/retention/rebuild_radar_counters.py` (8.00.00) rebuilds them from the
reviews that are stored, with the store's own bucketing (`radar_store.py` `counter_day`, `counter_metrics`,
`counter_score`), as absolute values. A second stored copy of a review, which the store counted nowhere, carries
`radar_not_counted: true` on its row (`NOT_COUNTED_FIELD`), and the rebuild skips it too:

```bash
python scripts/retention/rebuild_radar_counters.py                    # dry run: what it would write
python scripts/retention/rebuild_radar_counters.py --apply            # the deployment's Radar
python scripts/retention/rebuild_radar_counters.py --apply --workspace ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8 --brand example-air
```

A counter no stored review produces is set to 0, never deleted, including a day whose every review was erased (a
review and its counters land in one transaction, so none can still be on its way). The Scans are strongly consistent
and each put is conditional on the row as it was read, so a review stored during the run makes that put refuse
(`changed during rebuild`; run it again). A workspace's rows are written through its workspace layer, each partition
named in its owner list first, and the run bumps the scope's Radar `version` so cached reads move on. It reads the
table name from the core stack's `RadarTableName` output (`--radar-table` to name it).

## News: web search, Exa and the brand's feeds

`voc-radar-scan` (VocProcessingStack) files the NEWS of each brand: product releases and new features, product announcements and launches, promotions, partnerships, and company news, also when they are published outside the brand's own domains. Competitor sites are never crawled: the scan reads search results, the brand's feeds, and at most a few article pages (for a missing date).

**When it runs:**
- Once a day the worker checks whether a scan is due: Radar must track a brand (the brand list, or a legacy profile naming one), and the cadence must have elapsed.
- **Scan now** (admin, `POST /radar/scan`) ignores the cadence.
- Only one scan runs at a time.

**Sources:**
- **Web search**: the AgentCore web-search connector.
- **Exa** (exa.ai), a second index, once an admin stores an Exa API key (below). Small vendors' own sites and local press are often missing from the first index.
- **The brand's feeds** (`feed_urls`).

Without the web-search gateway, Exa key and feeds, a scan records `web_search_unavailable` and does nothing; with only some of them it uses those.

**The query plan.** Six kinds of query, each in the brand's effective language and then in English (once for an English brand): new features / release, launch / premiere, promotion / discount, partnership / integration, announcement, and company news. The first five quote the brand name; company news does not. The words per language are in `lambda/jobs/radar_scan/queries.py`. For a `.pl` brand "Acme":

| Type | Polish | English |
|---|---|---|
| features | `"Acme" nowe funkcje nowa wersja` | `"Acme" new features release` |
| launch | `"Acme" premiera` | `"Acme" launch` |
| promotion | `"Acme" promocja rabat` | `"Acme" promotion discount` |
| partnership | `"Acme" partnerstwo integracja` | `"Acme" partnership integration` |
| announcement | `"Acme" ogłasza` | `"Acme" announcement` |
| company news | `Acme aktualności` | `Acme news` |

A scan rarely affords all 12, so each brand keeps a cursor (`query_cursor`): a scan runs the plan from there and moves the cursor past the queries it ran, so successive scans cover every kind in turn. The brand's log line lists the types that ran (`pl:promotion`, …).

### Search terms

A brand's name can also be a common word. **Example Air** is the example: "air" is a common word, so `"Example Air" novinky` also finds articles about air quality in general. Two optional lists on the brand fix that (`lambda/shared/radar_brand_terms.py`, at most 8 each, each 1-60 characters after whitespace is folded, de-duplicated without regard to case; a double quote or a leading `-` is refused):

- **Search terms** (`search_terms`): words or phrases that name the company, such as its legal name (`Example Air Ltd`) and product names (`Example Air Miles`). They are added to every **general** news query as one group of quoted phrases, `("Example Air Ltd" OR "Example Air Miles")`, and to the Exa company-news query as plain words. The own-domain query and the Exa search on the brand's domains do not get them: those are already restricted to the brand's sites.
- **Exclude terms** (`exclude_terms`): words or phrases that mark a result as not about the brand (`air quality`). A result whose title or snippet contains one (case-insensitive) is dropped before any model call; when every result of a step is dropped, the step makes no model call. They are also sent to the providers: as `-"air quality"` on every web-search query, and the first one of at most five words as Exa's `excludeText` (Exa takes one phrase). The brand's log line counts the dropped results (`excluded`).

A query stays within the connector's 200 characters: terms are added whole, in the order given, as many as fit. For `"Example Air" nové funkce nová verze` with both lists above the web query is `"Example Air" nové funkce nová verze ("Example Air Ltd" OR "Example Air Miles") -"air quality"`. Whether a provider honours `OR` and `-"…"` is up to the provider; the exclude filter before the model call does not depend on it. In testing, the AgentCore web-search connector ignored `-"…"` (`"Example Air" news -"air quality"` returned the same pages as the query without the exclusion, only reordered), and it read `("A" OR "B")` as relevance hints, not a union (a query naming two unrelated brands returned pages about only one of them). So the exclude filter is what drops off-topic results, and a search term helps only as extra words for relevance.

**Search windows** (`jobs/radar_scan/windows.py`). A scan runs only part of the plan, so each search keeps its own window instead of one "since the last scan" for the brand: each plan query (`pl:features`, `en:launch`, …), the own-domain step and the Exa step asks for what was published since the day THAT search last ran, never more than 90 days back. A search that has never run (a new brand, a query type the rotation has not reached yet, Exa just configured) looks back 90 days. Feeds cost nothing extra to read again, so they always take the whole 90 days. A search that failed keeps its old window. A state row without `since_by_step` makes every search look back 90 days on the next scan. Windows overlap, and an item found again is merged into its record (see Dedupe), never filed twice.

**Steps per brand, in order.** Each step stops once the brand's share of the query cap is used. A web search, an Exa search and a feed fetch each cost 1.

1. **Feeds**: each feed URL, fetched only through the SSRF-guarded opener (`shared/http_utils.fetch_public_url`: https, at most 2 MB, 15 s, at most 3 redirects, every hop checked by the URL policy). A document that declares a `DOCTYPE` or an `ENTITY` is refused before it is parsed, and so is one that is not ASCII-compatible. RSS 2.0 and Atom 1.0 are read. The scan takes at most 30 items dated within the last 90 days (`pubDate` / `published` / `updated`) with an `https` link: the item's link is its citation, never the feed URL. A feed that fails is logged with its host only.
2. **News**: the next third of the brand's share (at least 1) of the rotated plan, each query published since that query last ran (90 days when it never ran).
3. **Own domains**: only when step 2 found no dated item and the brand has domains. One company-news query in the brand's language, restricted to its own domains, with **no** published-date filter, because a vendor's news pages are often undated. They are dated as described under "Missing dates" below.
4. **Exa**: only when a key is stored and steps 2 and 3 found no dated item. One search on the brand's domains (when it has some) and one company-news search in its language, both published since the Exa step last ran (90 days when it never ran). An Exa error is logged without the key, and the brand's scan goes on.
5. **More news**: the rest of the share continues the rotated plan.

Anything dated more than 90 days ago is not filed, whichever step found it. Each brand logs one line with counts per source (`web`, `exa`, `feed`) and per kind, never page text or the key. Your own brand name is not searched.

**What happens to the results:**
- One model call per step that has results (the `utility` surface: the model an administrator picks for Utility in
  Settings → AI model) turns them into news items: a short headline (`feature`), its `kind`, the date, and a short summary in the model's own words, in English whatever the results' language. The results reach the model only inside a `web_results` data block. The model keeps only news of that company itself: rumours, other companies, job posts and generic articles about the topic its name is about are ignored.
- **Kinds** (`kind`): `release` (a product release, new feature or version), `announcement` (a product announcement, launch, roadmap, beta), `promotion` (prices, discounts, campaigns), `partnership` (partners, integrations announced as a partnership, acquisitions), `news` (other company news: results, awards, people, events). An unknown kind is filed as `news`. A record without a kind reads as `release`.
- **Found via** (`found_via`): the sources that found it, `web`, `exa` and / or `feed` (a record without it reads `["web"]`). A merge keeps the earlier kind (unless it had none) and unions `found_via`.
- No search snippet is stored. A record keeps our summary, the cited URLs and titles, `source_kind` (`official` when a URL is on the brand's domains, otherwise `third_party`), `mentions`, `first_seen` and `last_seen`.
- **Missing dates.** A release without a date takes its cited result's published date, then a date written in a cited URL's path (`/changelog/2026-07-30-…`, `/blog/2026/07/30/…`). If that is missing too, the article page is fetched once, through the SSRF-guarded opener (`shared/http_utils.fetch_public_url`), and its published-date metadata is read. A scan fetches at most 5 pages. With no date found, the release is first matched against the brand's whole timeline (so an undated mention joins the dated record of the same feature); a new one is dated by first sighting, flagged `date_approximate`, and shown as "Date not published, first found <day>" (the assistant says "first found <day>").
- **Same name, one record** (`lambda/shared/radar_release_merge.py`). Before anything else, an item whose headline equals a stored release's of the brand (case, repeated spaces and punctuation at the ends ignored) merges into it at ANY date. The releases route folds records of one name into one on the way out too, so older duplicates read as one: the official, then dated, then newest one gives the name, date and summary; citations are unioned and cleaned, `mentions` are summed. The All brands release counts count distinct names.
- **Dedupe.** Two checks against the brand's releases within ±60 days (an undated item: the whole timeline), in order. First, the **same page**: a release that already cites one of the item's pages (the same page however it is spelled: `www.`, a trailing slash, query order and tracking parameters do not count, as under "Clean citations") is the same story, however differently the two sources word it. A page that lists many stories never decides this (`lambda/shared/radar_listing_pages.py`), so two stories that both cite `example.com/aktualnosci/programy.html` stay two records: the home page (`/` without a query), a `page` / `paged` / `offset` / `start` query parameter, a last path segment that is a section word (`news`, `blog`, `press`, `newsroom`, `changelog`, `aktualnosci`, `novinky`, `nachrichten`, `actualites`, `noticias`, … in the scan's languages), a `category` / `tag` / `topic` / `author` / `archive` / `page` segment, a date archive ending in a year or a year and month (`/2026/10/`), one plain word with no `-`, `_` or digit under a section word (`/aktualnosci/programy.html`, `/news/products`), and a page two or more stored records of the brand already cite. Such a page still counts as a citation, and the embedding check still runs. A one-word article under a section (`/blog/loops`) loses only this shortcut. Otherwise the headline is embedded with Titan V2, and a cosine of at least 0.86 matches. A match merges the two: URLs and titles are unioned, `found_via` is unioned and `mentions` goes up. The record keeps its kind, and an official source wins the feature name and the date.
- **Clean citations** (`shared/radar_citations.py`). Before a release is stored, and again when the releases route answers (so older records show clean too), its links are cleaned. The host is lower-cased, and the `#fragment` and tracking parameters (`utm_*`, `gclid`, `fbclid`, …) are dropped. Links that differ only by `http`/`https`, a leading `www.`, a trailing slash or query order count as one page, so each page is listed once, with its title beside it. Links on `https` are listed before `http` ones. An `http` link is kept, because whether the site serves `https` is not known. Machine feeds are never shown as a citation: a path that ends in `.json`, `.xml`, `.rss` or `.atom`, or that has a `rss`, `feed`, `feeds` or `atom` segment (`example-air.example/rss/changelog.json`). A feed can still date a release or mark it official. A release whose only sources are feeds is not filed. A link without a title shows its host and path. The route blanks the title of an index page (a listing page by the rules under Dedupe, or a page two or more of the returned releases cite): its title names whichever story headed the page when it was searched, not this release.
- **Citations must name the brand** (`lambda/shared/radar_brand_citations.py`). A link stays when it is on one of the brand's own domains, or its title or URL (host and path) contains the brand name or one of its search terms as whole words: case and accents are ignored and every run of punctuation reads as a space, so `Example Air` matches `example-air.example/blog/…` and `exampleair`, while `Globex` does not match `globexia`. The query string is ignored. The scan drops other links before filing (an item left with none is not filed), and the route drops them again on the way out (an older release keeps its record, with only the links that pass).

**Exa.** Admins store the key in **Administration → Sources → Radar** (`PUT /radar/settings/exa-key {api_key}`; `DELETE` removes it; `settings.exa_configured` says whether one is stored). The key is kept as an SSM Parameter Store **SecureString** (standard tier, so no monthly cost; encrypted with the AWS-managed `alias/aws/ssm` key) named `/voc/radar/exa-api-key`, or `/<prefix>-voc/radar/exa-api-key` on a prefixed deployment. The Radar API creates the parameter on the first save and deletes it on removal; CloudFormation never creates it. The key is never returned, logged or put in an error message. Only `voc-radar-api` (put, delete, and a read without decryption) and `voc-radar-scan` (a decrypted read) may touch that one parameter.
- **A workspace's own key**. Inside a workspace the same routes store and remove that workspace's key, by its admins acting as themselves (a delegated caller, an MCP token or an agent, is refused, as for every workspace admin setting). It is a SecureString in the workspace's credentials ([multi-workspace.md](multi-workspace.md#credentials)), `/voc/ws/{ws}/credentials/_radar_exa`, holding `{"api_key": "…"}`, standard tier, encrypted with the deployment's customer-managed key (`shared/workspace_credentials.py`). The integrations and scrapers APIs' `credentials/*` grant would cover that name too; since 8.00.00 an explicit Deny on `credentials/_*` and on the key's use for those names keeps them off it in IAM (`lib/utils/workspace-secrets.ts`), and the integrations status lists the path without decryption, then reads each plugin's own name. Each save or removal first writes a row in the workspace's audit (`AUDIT#WS#{ws}`, kind `radar_exa_key`: who and the asked `save` / `remove`, never the key), and one that then fails writes a second row with `failed: true`. `settings.exa_configured` inside the workspace says whether its own key is stored (a read without decryption; an unreadable status reads as not stored, logged). Its scan reads it decrypted once per scan (`load_workspace_exa_key`); a key that cannot be read or is not `{"api_key": text}` is skipped with a warning (never its value), and the scan goes on with web search and feeds. IAM: `voc-radar-api` may get, put and delete that one name in any one workspace id segment; `voc-radar-scan` may get it (`lib/utils/workspace-secrets.ts`). The boundary is that SSM resource: both roles already hold the deployment's key for their tables, so the `kms:Encrypt` / `kms:Decrypt` statements through SSM for the name only record what the key's use there is for. The workspace's hard delete removes it with its other credentials. The operator-run migration into `default` copies the deployment's key into default's own ([multi-workspace.md](multi-workspace.md)).
- **What leaves AWS:** only the brand's name, the search words and its domains, sent to `https://api.exa.ai/search` with the key. No feedback, no review text, no user data.
- **Cost:** pay-per-use, about **$5 per 1,000 Exa searches** (exa.ai pricing). A scan runs at most 2 per brand, within the query cap. Nothing is paid without a key.
- A stack delete with `-c protectData=false` deployed (a teardown, [deployment.md](deployment.md#teardown-with--c-protectdatafalse-back-up-first)) deletes the deployment's key parameter too, since 8.00.00 (`lib/stacks/radar-exa-key-cleanup.ts`, a custom resource of VocProcessingStack, beside `voc-radar-scan`, whose role may delete only that parameter and describe its own stack; VocProcessingStack is deleted after VocApiStack, whose Radar API writes the key, so no save follows the delete). It deletes only while VocProcessingStack is `DELETE_IN_PROGRESS`: the rollback of a failed update, or a release that drops the resource, also sends its Delete, and the key stays then (as it does when the stack's status cannot be read). With `protectData` on (the default) the key stays, as the data does, for the redeploy. A workspace's own key goes with the workspace's hard delete.

**Requirements:**
- The search filters need web-search connector **1.2.0** or later. `VocWebSearchStack` pins the gateway target with a custom resource (`lib/stacks/web-search-connector-pin.ts`, `UpdateGatewayTarget` with `source.version`), because the CloudFormation `ConnectorSource` schema has no version field.
- The update is in place: the target keeps its name, so the tool name `web-search-tool___WebSearch` does not change.
- Without the web-search gateway the web steps are skipped (Exa and feeds still run when available).

## Administration → Sources → Radar

`/admin/sources/radar`, admins only: the Radar card in Administration → Sources → Source settings' **Advanced** fold, which the address opens. From top to bottom:

- **Brands tracked** (`GET /radar/brands`, saved whole with `PUT /radar/brands`): each brand with its origin (**Brand list** or **Source profile**), its 90-day review count (from `GET /radar`), its domains, its search language and its news feeds and, for a legacy brand, the source profiles naming it. **Edit** opens a brand's domains, **Search language** (**Auto (from the domain: Polish)** names the `effective_language` the server derived; or one of 16 languages, named in the UI language) and **News feeds** (up to 3 https RSS / Atom links, one per line or comma separated; a fourth or a non-https link holds **Save brands** back), **Search terms** and **Exclude terms** (one per line; a ninth term, one over 60 characters, a double quote or a leading `-` holds **Save brands** back) in place; **Remove** (list brands only) asks first and says what happens: its stored reviews and releases are kept, the release scan stops searching for it, and sources still set to it stop importing until they get another brand. **Add a brand** takes a name and domains, and the same language, feeds and terms under **More options**. Nothing is written until **Save brands**; a refused save shows the server's reason.
- **How Radar works**: the three steps of [Turning it on](#turning-it-on), in short.
- The scan settings (`PUT /radar/settings`):

| Setting | Default | Range |
|---|---|---|
| Scan cadence | weekly | daily, weekly, monthly |
| Brands per scan | 10 | 1-25 (the first ones: the brand list in order, then legacy profile brands) |
| Web searches per scan | 30 | 1-100, shared equally between the brands (at least 1 each); web searches, Exa searches and feed fetches all count |
| Exa API key | none | optional; `exa_configured` shows whether one is stored |

**Exa (second search index)**, below the scan settings: whether an Exa API key is stored (**Configured** / **Not configured**, from `settings.exa_configured`), a password box with **Save key** (`PUT /radar/settings/exa-key`; the box is cleared after a save and the key is never shown back) and, once stored, **Remove key** behind a confirm (`DELETE`). Inside a workspace the card also says the key is the workspace's own and that Remove removes it there only.

The tab also shows the last scan and the **Scan now** button.

## The Radar page

One view per brand, chosen with a selector, over the last 7, 30, 90 or 365 days (`?brand=`, `?days=`). Top to bottom:

- **Summary strip** (three tiles):
  - **Their sentiment against yours**: their positive share next to yours for the window (`compare.overall`), with both review counts. It says so instead of comparing when either side is missing or they have fewer than 10 reviews. Opens their reviews.
  - **New releases**: how many have a release date in the window, and the newest one's title. Opens the releases list.
  - **Biggest gap**: the category with the widest positive-share gap among the rows that can be compared ("They lead on X by N points", "You lead on …", "You are even on …"), or "Not enough reviews to compare yet". Opens their reviews in that category.
- **Compared with us:** per category where the brand has reviews, their positive share and volume against yours, and a verdict ("they are better", "we are better" or "even", with a 10-point margin).
  - A category needs at least **10 of their reviews** in the window for a verdict (`MIN_COMPARE_REVIEWS`); below that the row reads "Not enough reviews to compare" (`too_few: true`, `verdict: null`) and one footnote under the table says why. The morning brief's "where they beat us" card follows the same rule.
  - Your side comes from your aggregates, and only for categories you may see.
  - A user whose source access hides one of your own sources gets the "us" side of the sources they may see (8.00.00): the aggregator also counts each category and sentiment pair per source (`METRIC#daily_source_category_sentiment#<source>#<category>#<label>`), and the side sums the visible sources' rows (`lambda/shared/radar_ours.py`, the categories read concurrently). The overall row sums each visible source's own sentiment counters (`METRIC#daily_profile_sentiment#<source>#<label>`, the source profile's), which count a review in any category, as the plain totals do for a user who sees every source, so a review filed under a category that has since left your taxonomy counts too; with a category restriction as well, it sums your visible categories. Those per-pair rows start with 8.00.00: a window reaching back before it counts only what was written since, until an operator rebuilds the counters (`scripts/retention/rebuild_aggregates.py`, see the upgrade notes). A threshold trigger over an automation's sources reads the same rows per category, and per subcategory the aggregator's subcategory count per source (`METRIC#daily_source_subcategory#<source>#<category>#<subcategory>`) ([autonomous-agents.md](autonomous-agents.md#triggers-and-budgets)). The morning brief's "where they beat us" card does the same.
- **Love / hate:** the top praise and complaint themes, grouped by top-level category (one heading with its count, the subcategory themes under it with theirs), up to 2 quotes per theme. A quote appears once per column, under its highest-ranked theme. Quotes are PII-redacted again on the way out.
  - Themes are read from up to the 1,000 newest reviews of the window.
  - Categories the user may not see are left out.
- **News and releases:** compact rows, newest first: kind icon, title, date (or a muted "first found <day>"), the first source's site and **Official** when it is on the brand's own domains. The newest 5 show; **Show all N** lists the rest under month headings. A row's title opens its summary, mentions and every source link. Chips above the list (**All** and the five kinds) filter it; the All brands feed has the same rows and chips.
- **Sentiment trend** (last): reviews per day (bars, "Reviews" axis) and the average sentiment (a straight line, "Average sentiment" axis), with a legend, over every day of the window (days without reviews show none). Below 10 reviews in the window it shows a sentence and a link to read them instead of a chart.

Admins see one status line next to **Configure** in the page header: the last scan's date (its status and counts on hover) and **Scan now**.

**All brands.** With two brands or more, the selector's first choice is **All brands** (`?brand=all`,
shareable; the page still opens on the first brand without one), read with `GET /radar/all` for the
same window. A **Brands** table lists every brand (reviews, sentiment in words with the positive and
negative shares, releases in the window, latest news with its kind); a brand's name opens its own view. Below it,
**Latest news across brands** is the releases timeline for every brand at once, newest first, each
item naming its brand. When there are more than 100, it says "Showing the newest 100 of N". On a
phone the table scrolls sideways inside its card.
**Also on Home.** The morning brief carries up to 3 Radar cards (a tracked brand's new releases
since the previous brief, a clear rise in its complaints, and "where they beat us"), each with
**Open Radar** to this page for the brand. Same visibility rules as here. See
[briefing.md](briefing.md#radar-cards).

### Reading the reviews

Every number on the page opens the reviews behind it, in a **"<brand> reviews"** dialog:

| Click | Opens |
|---|---|
| A love / hate category heading, a theme's "N reviews" or one of its quotes | that category and subcategory, positive (love) or negative (hate); a theme without a subcategory lists only the reviews without one |
| The **Their sentiment against yours** tile | every review in the window |
| A bar of the sentiment trend, or a day under **Read a day's reviews** (the keyboard route) | that day's reviews |
| A category's **Them** cell in "Compared with us" | the brand's reviews in that category |

- The active filters show as chips (category, subcategory, sentiment, day). Each one clears on its own; clearing the category also clears its subcategory. A sentiment select narrows further.
- Each review shows its date, sentiment, category / subcategory, rating, the whole text ("Show more" for long ones), the problem summary and a link to its source page (web links only).
- 25 reviews at a time; **Load more** continues.
- The texts are PII-redacted again on the way out, like the quotes. Author names and emails are never sent.
- Categories the user may not see are never listed.

With no Radar source yet, the page explains how to add one. Admins get a **Set up Radar** link there, and a **Configure** link in the page header at all times, both to **Administration → Sources → Radar**.

## API (`voc-radar-api`)

| Method | Path | Who | What |
|---|---|---|---|
| GET | `/radar` | signed in | brands (`key`, `label`, `domains`, `origin`, `sources` = the legacy source profile ids naming the brand, `fed_by` = inside a workspace the workspace's scrapers, app connectors and review pages naming it, each "name (plugin)", null outside one) with 90-day totals, last scan, settings |
| GET | `/radar/all?days=` | signed in | "All brands": every visible brand with its totals over `days`, `releases_in_window` and `latest_release`, then one release feed of every brand (`brand: {key, label}`, newest first, at most 100; `releases_total` / `releases_capped` say when there were more). `releases_total` and each brand's `releases_in_window` are exact: a brand whose read reaches 100 records is counted with one `Select=COUNT` query. A brand label whose key would be `all` is refused when the brand list is saved |
| GET | `/radar/brands` | signed in | the effective brands `{brands: [{key, label, domains, origin: 'list'\|'profile', sources, fed_by, language, effective_language, feed_urls, search_terms, exclude_terms}]}`: the list in order, then legacy profile brands (`language` null = auto; `fed_by` as on `GET /radar`, read fresh from the workspace's config rows; null outside a workspace by design, since the deployment's sources live in the shared secret, which the Radar API never reads) |
| PUT | `/radar/brands` | admin | replace the list: body `{brands: [{label, domains?, language?, feed_urls?, search_terms?, exclude_terms?}]}` -> `{success, brands}` (the GET shape). At most 25 brands, unique keys, at most 10 domains, 3 feed URLs, 8 search terms and 8 exclude terms each, a language from the list above or empty / `auto`; 400 with the reason otherwise. Never deletes stored reviews or releases |
| GET | `/radar/brands/{brand}?days=` | signed in | totals, trend, love / hate |
| GET | `/radar/brands/{brand}/releases?days=` | signed in | news items (default 365 days, at most 50), each with `kind` and `found_via` |
| GET | `/radar/brands/{brand}/compare?days=` | signed in | per-category comparison (their volume counts distinct reviews, like the list): `{categories: [{category, theirs, ours, too_few, verdict}], ours_available, overall: {theirs, ours}}`; a side is `{volume, positive_share, negative_share}`, `too_few` = fewer than 10 of their reviews (then `verdict: null`), `overall` = the whole window per side (`ours` null without `ours_available`; summed over your visible categories when your category access is restricted, and over your visible sources when your source access hides one of yours) |
| GET | `/radar/brands/{brand}/page?days=` | signed in | what the Radar page reads for a brand, in one request: `{detail, releases, compare}` = the three answers above (releases over their own 365 days); one read of the brand list and profiles, and one cold start instead of three parallel ones ([caching.md → First load](caching.md#first-load)) |
| GET | `/radar/brands/{brand}/reviews?days=&category=&subcategory=&sentiment=&day=&cursor=&limit=` | signed in | the reviews themselves, newest first (below) |
| GET | `/radar/brands/{brand}/reviews/{feedback_id}` | signed in | one review for the review modal: `{brand: {key, label}, review}` = the list fields plus `persona_name`, `persona_type`, `journey_stage`, `impact_area`, `problem_root_cause_hypothesis`, `source_created_at`, `source_channel`, `language` when set (redacted like the list, never the author). 404 when absent, of a hidden brand, or in a category the caller may not see |
| GET / PUT | `/radar/settings` | GET signed in, PUT admin | the scan settings; GET adds `exa_configured` (also in `GET /radar` `settings`) |
| PUT / DELETE | `/radar/settings/exa-key` | admin (inside a workspace its admins, never a delegated caller) | store `{api_key}` (8-200 of `A-Za-z0-9_-`) / remove the Exa key -> `{success: true, exa_configured}`; the deployment's outside a workspace, the workspace's own inside one (audited); the key is never returned |
| POST | `/radar/scan` | admin | start a scan (202; 400 "No Radar brand yet" while nothing is tracked); the last scan is `last_scan` on `GET /radar` |

- A brand the caller may not see is answered 404. A listed brand no legacy profile names is visible to every signed-in user; one that a restricted legacy profile names is visible only to callers granted that source.
- Every route sits under the `/radar` and `/radar/{proxy+}` API Gateway resources.

**`GET /radar/brands/{brand}/reviews`** (`lambda/shared/radar_reviews.py`):
- Reads the brand's month partitions newest first, over `days` (default 90, at most 365), and filters in code.
- `category`: one category. A category the caller may not see answers an empty list.
- `subcategory`: one subcategory. An empty value (`subcategory=`) means "reviews without a subcategory".
- `sentiment`: `positive`, `negative`, `neutral` or `mixed`.
- `day=YYYY-MM-DD`: that one day, which must be inside the `days` window.
- `limit`: default 25, capped at 50.
- Answer: `{brand, reviews, next_cursor, limit}`. Each review is `{feedback_id, day, text, sentiment_label, sentiment_score, category, subcategory, source_platform}`, plus `title`, `quote`, `rating`, `urgency`, `problem_summary` and `source_url` (http(s) only) when set.
  - The texts are pattern-redacted and clipped (text 5,000 characters, the others 500).
  - Never `author` or an email.
  - `day` is the day the review was written (`radar_day`; for a row stored before `radar_day` existed, computed the same way from `source_created_at`), the date the review modal shows too. The modal adds a labelled "Source date" only when the source's own timestamp names another day.
  - The same review stored twice (same text and written day, e.g. a file imported twice) is listed once per page. Both stored copies are kept; nothing is deleted.
  - The counts on the page come from that same reading: the brand total and per-sentiment counts (`GET /radar`, `GET /radar/brands/{brand}`), the daily trend, and each love / hate theme's count. So a second stored copy counts once, the counts follow the caller's category access like the list does, and "Read the 2 reviews" opens 2 (`shared/radar_counts.py`). A window holding more than 2,000 stored reviews falls back to the daily counters, which count each review once too: a second stored copy (same written day and text) fails the review's content marker (`RADARTEXT#{brand}` / `{day}#{sha256 of the text}`, `shared/radar_store.py`) and moves no counter (a copy stored before 8.00.00 has no marker, so a later copy of it counts once more; a review with no text is counted each time). An erasure of the review deletes its content marker with it; an erasure of a not-counted copy leaves the counted original's marker (the marker's `feedback_id` is the original's). A review with no text is never merged with another one.
- Paging: `next_cursor` is opaque base64url JSON of the last review's key. Pass it back as `cursor`; it is `null` at the end.
  - A request reads at most 1,000 stored reviews. A sparse filter can therefore answer fewer reviews (even none) with a cursor to go on.
  - A cursor that does not decode, names another brand or partition, or falls outside the window is a 400. So are an unknown sentiment and a malformed or out-of-window day.
- The assistant's `get_radar` (core pack, read-only) calls these routes as the user. In its view `brands` each brand's
  `sources` is passed on as `profile_sources` with a note: it lists only legacy source profiles, so a brand fed by
  scrapers, review pages or app connectors (`radar_brand`) shows an empty list there; inside a workspace `fed_by`
  names those sources, and outside one (`fed_by` null) `list_scrapers` does. To check that an import reached Radar,
  the assistant reads the run (`get_source_run`) and the per-brand review totals (`get_radar` without a brand).
  - `list_scrapers` (scrapers pack) lists the scrapers AND, as `connectors`, every iOS / Android app connector and
    Web Reviews page with the `radar_brand` it feeds. It reads `GET /scrapers/connectors` on the scrapers API
    (the same configs `GET /integrations/<source>/apps` returns to any signed-in user, only `source, id, app_name,
    app_id, package_name, url, enabled, frequency_minutes, source_id, radar_brand`), because the assistant may invoke
    the scrapers API and not the integrations API. `save_radar_brands` may set `search_terms` and `exclude_terms`
    (same bounds as the route; a brand the card names none for keeps its stored ones).
  - With a brand and no view it answers in ONE call: the summary, the newest 12 releases and the comparison together (the three routes read in parallel).
  - Each release reaches the model as ready-made markdown `links` ("Coding sessions · Jun 11"): https only (an `http` link is upgraded), one per page across the list, no raw `urls` / `titles`. A compare row with fewer than 10 of their reviews carries `small_sample: true`, and the system prompt asks the answer to say so.
- Plan think steps read `get_radar` too since 8.00.00, as their approver (`voc-plan-step` may invoke the Radar API, read only: `save_radar_brands` and `run_radar_scan` stay approval cards in the chat, never a plan step; [assistant-plan-mode.md](assistant-plan-mode.md)). On `/mcp/global` the read is `radar_read`: the brands and their totals, or one brand's reviews ([mcp.md](mcp.md)).

## Cost

- Nothing runs without a Radar brand: the deployment's daily check is two settings reads. The tick also lists the
  active workspaces (one Query a page) and starts one scan run per workspace; a run with no brand, or not due yet,
  costs a status read and its settings reads.
- A scan costs at most `query_cap` paid calls (web searches, Exa searches at about $5 per 1,000, feed fetches), at most 5 model calls per brand (one per step with results), one embedding per item found, and at most 5 article page fetches.
- The Exa key is a standard SSM parameter, the deployment's and each workspace's: no monthly cost.
- Reviews of a Radar source cost the same enrichment as your own.
