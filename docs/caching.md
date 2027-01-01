# Read caching

When no new reviews arrive, the dashboards ask the same questions again and again.
The API remembers its answers and works out whether they are still current,
without any cache service to pay for. There is no API Gateway cache cluster,
ElastiCache or DAX: everything is pay-per-use DynamoDB plus Lambda memory. This page is for
operators and contributors who need to know how fresh an answer is and how to check it.

There are three layers:

| Layer | Where | What it saves | Lifetime |
|---|---|---|---|
| Version counters | `voc-aggregates` / `voc-radar` rows | — (tells the other two layers whether anything changed) | permanent, only ever incremented |
| Warm-container memo | Lambda memory (`lambda/shared/response_cache.py`) | the route's DynamoDB reads and CPU | at most 10 min, LRU of about 200 answers / 5 MB per container |
| HTTP revalidation | `ETag` / `If-None-Match` (`lambda/shared/http_cache.py`) | the response body on the wire, plus the browser's JSON parse | the browser keeps it, but must check it on every use |

## 1. Version counters (`lambda/shared/data_version.py`)

| Row | Covers | Bumped by (once per batch or request, never per record) |
|---|---|---|
| `voc-aggregates` `METRIC#meta / data_version` | feedback data | the aggregator, once per DynamoDB Streams batch that carried a feedback write; the category-reprocess worker at each page checkpoint and when an invocation ends (completion, hand-over, cancel, failure); `voc-retention` after a run that deleted something; `PUT /feedback/{id}/category`, `PUT /feedback/{id}/dimensions` and `PUT /data-explorer/feedback`, so a person sees their own correction straight away instead of after the stream catches up |
| `voc-aggregates` `METRIC#meta / config_version` (a workspace's own: `WS#{ws}#METRIC#meta / config_version`) | settings that change what reads return | the scope the save acts in (inside a workspace, that workspace's row only): `PUT /settings/categories`, `/settings/brand`, `/settings/sources`, `/settings/dimensions` (also the inbox's "add feedback type" dimension), `PUT /users/{u}/category-access`, `PUT /projects/prioritization/config`; the deployment's row only: `PUT /settings/model`, `PUT /settings/retention-windows` |
| `voc-radar` `SETTINGS#radar / version` (a workspace's own: `WS#{ws}#SETTINGS#radar / version`) | Radar data | the processor, once per SQS batch that stored a Radar review; the Radar scan when it records its outcome (after it has filed the releases); `voc-retention` after a run that deleted Radar reviews; `PUT /radar/brands`, `PUT /radar/settings`, `PUT` / `DELETE /radar/settings/exa-key`; inside a workspace, the workspace's row (its scan, its routes) |

Each row holds `v` (incremented with `ADD`) and `updated_at`. A bump never fails the
write it follows: if it fails, the error is logged and cached answers fall back on
their 10-minute maximum age.

Reads take one strongly consistent `BatchGetItem`. It fetches `data_version`,
`config_version` and the earliest-data watermark (`METRIC#meta / earliest_date`)
together, plus the Radar counter on Radar routes. That replaces the single
watermark `get_item` the metrics routes already made, so a request still costs one
round trip. If the version read fails, or comes back incomplete or malformed, that
request is served live (no memo) and the watermark falls back to a plain `get_item`.

## 2. Warm-container memo (`lambda/shared/response_cache.py`)

Routes opt in with `@memoized_route`:

- **metrics**: `/metrics/summary|sentiment|categories|sources|personas|dimensions|data-quality|github`,
  `/feedback`, `/feedback/urgent`, `/feedback/search`, `/feedback/entities` and `/feedback/problems`,
  including paged requests (the cursor is part of the query).
- **Radar**: `GET /radar`, `/radar/all`, `/radar/brands`, `/radar/brands/{b}` and its `/releases`, `/compare`,
  `/page` and `/reviews`.

The cache key is the route, the workspace the request acts in (`X-Workspace-Id`, or none:
deployment-wide; [Multi-workspace](multi-workspace.md)), the path, the normalized query string, today's UTC date,
the caller's scope fingerprint and the versions (with the watermark). In a workspace the versions read takes the
workspace's own `WS#{ws}#METRIC#meta / data_version` and watermark (the aggregator, the feedback edits and the
Data Explorer's edits bump it for that workspace's writes only) and its own `config_version` (its settings saves bump it: a save in one
workspace refreshes only that workspace's cached reads; nothing the deployment saves changes a workspace's answer,
its settings being its own or the defaults and a caller's category access in the scope fingerprint), so an answer
never crosses from the deployment to a workspace or between workspaces. The resolved
`days` window follows from the query, the watermark and the date. The scope
fingerprint is a SHA-256 of the full category and source rule plus the admin and
delegated flags. **The scope is resolved on every request before the memo is
consulted**, so a change to someone's access applies on their next request, and two
callers with different scopes never share an answer.

The memo never stores:

- an answer that reports a partial read (`is_partial`, `is_partial_window` or a `partial_reason`);
- `success: false`, an error, or a non-200 `Response`;
- anything that is not a JSON object;
- an answer when the version read failed.

Hits are deep copies, so later framework steps cannot change a stored entry.

**Settings reads are deliberately not memoized.** Each public settings GET
(`/settings/brand`, `/categories`, `/dimensions`, `/sources`, `/model`) is a single
`GetItem`. Checking freshness would cost the same read, so a cache would save
nothing. They
still get the HTTP revalidation below, and their saves bump `config_version`, which
the metrics and Radar entries depend on.

### Freshness by data class

| Data class | Becomes stale when | Then |
|---|---|---|
| Feedback metrics and lists | a stream batch, an edit, a reprocess checkpoint or a retention delete bumps `data_version` | the next request recomputes |
| Settings-dependent answers (labels, dimensions, visible categories and sources) | a settings or category-access save bumps `config_version` | the next request recomputes |
| Radar (reviews, releases, brands, scan outcome) | the processor, the scan or a Radar save bumps the Radar version (Compare also depends on `data_version`) | the next request recomputes |
| "Today" windows | the UTC date changes | a new key |
| Anything in the memo | 10 minutes old, even with no bump (a safety net for a lost bump) | evicted |

## 3. HTTP revalidation (every API Lambda, `create_api_resolver`)

- A GET that answers 200 with JSON gets `ETag: W/"<first 32 hex of SHA-256(body)>"`,
  `Cache-Control: private, no-cache` and `Vary: Authorization, X-Workspace-Id, X-Board-Workspace` (an answer depends
  on the caller, on the workspace the request acts in, and on a public board page's workspace). The browser may keep
  the answer but must ask again every time. If the request's `If-None-Match` matches,
  the answer is a **304 with an empty body**, still carrying the ETag and CORS headers.
  There is never a `max-age`: a browser cache is keyed by URL, not by user, and only
  the server's versions decide whether an answer is fresh.
- GETs of per-user live state get `Cache-Control: private, no-store` and no tag. That
  covers chat conversations, agent runs, plans, every `…/jobs` poll, the brief,
  reprocess, erasure, manual-import parse polls, scraper status,
  `/sources/status`, `/integrations/status`, connect tokens and the MCP OAuth routes, memory
  import polls (`/memory/imports/{id}`), voting sessions, the system log search
  (`/logs/system`), the caller's way of working (`/users/me/ai-mode`), a document's comments and review link, and
  the review page's `/review/{share_id}`. The full list is
  `NO_STORE_PATTERNS`. Any other GET that is not a
  200 JSON answer gets `no-store` too. Several of these polls now also wake on a push notice
  ([docs/realtime.md](realtime.md)) and poll slower while the page is subscribed; the poll itself
  and its `no-store` answer are unchanged.
- `ETag` is in `Access-Control-Expose-Headers`, both on the Lambdas' own CORS and on
  the gateway responses (`lib/stacks/api-gateway.ts`). `If-None-Match` is not in the
  allowed request headers on purpose: the browser's HTTP cache adds it when
  revalidating, and headers the cache adds itself need no preflight entry. The REST
  Lambda proxy passes a 304 through unchanged, and gateway errors (4XX/5XX) are not
  involved.

## IAM

- The bumps need `UpdateItem`, and each grant added for them is pinned by
  `dynamodb:LeadingKeys` to the version partition: feedback edit, data explorer and
  users on aggregates `METRIC#meta` and one workspace id's `WS#{ws}#METRIC#meta` (each workspace's own versions),
  and the Radar API and Radar scan on Radar
  `SETTINGS#radar` and one workspace id's `WS#{ws}#SETTINGS#radar` (each workspace's own Radar counter).
- The Radar API holds `BatchGetItem` on both tables.
- Every other writer already holds `UpdateItem` (the processing role, reprocess,
  retention and settings). The metrics role holds `BatchGetItem`.
- `lib/stacks/api-stack-cache-versions.test.ts` checks these grants.

## First load

A first visit to a page pays for the app shell download and for each Lambda's cold start (Init of about
1.1–1.8 s in testing, against warm invocations of tens of milliseconds). Three design choices keep that small:

- **Radar reads a brand in one request.** `GET /radar/brands/{brand}/page` returns the brand detail, its
  releases and the comparison in one answer, memoized like its parts. Three parallel requests to a cold
  `voc-radar-api` could start a second execution environment and pay a second Init. A `?brand=` link starts that
  read beside `/radar`, and the categories config and source profiles used for labels start at mount instead of
  after the first render. `Radar.requests.test.tsx` and `test_radar_brand_page.py` cover it.
- **The app shell does not import the charts library.** `clsx` is a dependency of `recharts`, so the bundler would put
  it in `vendor-recharts`, and every first load would fetch 389 KB of charts (114 KB gzipped). `vendorChunks.json`
  (read by `vite.config.ts`) lists `clsx` beside React, and `src/build/vendorChunks.test.ts` fails when another shared
  dependency is left unlisted.
- **The floating assistant panel is a lazy chunk.** It renders only once opened, so it and `react-markdown`
  (156 KB) load on demand.

With these, the JavaScript fetched before any page chunk (entry plus `modulepreload`s, measured on a local Vite 8
build) was 950 KB (293 KB gzipped) when last measured, against 1,699 KB (516 KB gzipped) without them.

Pages that already make one round of requests (Participants, Data Explorer) are left with the cold start. Lambda
SnapStart would cut it to a restore (p50 460–500 ms, measured on the four APIs that support it), but it is a fixed
monthly cache charge, so it is off by default ([TENETS.md](../TENETS.md), tenet 7) and opt-in with
`-c snapStart=true` for those four only ([lambda-sizing.md](lambda-sizing.md#snapstart-off-by-default)).

## Expected savings

- **A memo hit** costs the version read: 3 RCU (three small items read strongly
  consistently; 4 RCU on Radar). It replaces the route's own reads:
  - Item-path routes go through per-day `gsi1-by-date` walks: restricted callers,
    any source/channel/dimension/tag filter, `/feedback` lists and search, entities,
    personas. Those read roughly 100 to 2,000+ RCU per call over 7 to 30 days of
    reviews (128 RCU per 1 MB page). A hit saves about **97–99 %+** of that, cuts
    latency from hundreds of milliseconds to tens, and frees the Lambda's CPU.
  - Unrestricted routes served from the aggregates read a few RCU (one bounded
    `Query`). There a hit costs about the same as no cache: the strongly consistent
    version read costs 3 RCU against a 0.5 RCU eventually consistent watermark read, which is the
    price of seeing your own writes straight away.
- **A miss** costs 2.5 RCU more than an uncached read, again because the version read is
  strongly consistent.
- **Hit rate.** This is an estimate, not measured: every ingestion batch bumps
  `data_version`. Between scheduled ingests, or overnight, repeated navigation (Home,
  Dashboard, Categories and back) should be answered mostly from memory by warm
  containers. With a 10-minute age limit and per-container memory, expect a 30–60 %
  hit rate on the item-path routes during working hours, and higher on quiet
  deployments. Expect the most saved DynamoDB reads on deployments with many
  restricted (non-admin) users.
- **A 304** saves the response bytes (feedback pages run to tens or hundreds of KB)
  and the browser's parse. The server still answers, from the memo when it can.

## How to verify

```bash
API=$(aws cloudformation describe-stacks --stack-name VocApiStack \
  --query 'Stacks[0].Outputs[?OutputKey==`ApiEndpoint`].OutputValue' --output text)
TOKEN=...   # a Cognito IdToken (see docs/deployment.md)

# 1. First call: 200, an ETag, revalidation headers
curl -s -D - -o /dev/null -H "Authorization: Bearer $TOKEN" "${API%/}/metrics/summary?days=30" \
  | grep -i -E '^(HTTP|etag|cache-control|vary)'

# 2. Same call with the tag: 304, empty body
ETAG='W/"…"'   # from step 1
curl -s -D - -o /dev/null -H "Authorization: Bearer $TOKEN" -H "If-None-Match: $ETAG" \
  "${API%/}/metrics/summary?days=30" | head -1        # HTTP/2 304

# 3. A live route is never stored
curl -s -D - -o /dev/null -H "Authorization: Bearer $TOKEN" "${API%/}/chat/conversations/_list" \
  | grep -i cache-control                              # private, no-store

# 4. The counters (read-only; the table name is the AggregatesTableName output of VocCoreStack)
# (a workspace's own: "WS#<ws>#METRIC#meta" in place of "METRIC#meta")
aws dynamodb batch-get-item --request-items '{"voc-aggregates-<account>-<region>":{"Keys":[
  {"pk":{"S":"METRIC#meta"},"sk":{"S":"data_version"}},
  {"pk":{"S":"METRIC#meta"},"sk":{"S":"config_version"}}]}}'
```

Then change a review's category in the UI and repeat step 1. The ETag changes,
because the edit bumped `data_version`. In the browser's network tab, revalidated
requests show `304`.

## Bedrock prompt cache (8.00.00)

The model calls put Converse `cachePoint` blocks where a large part of the request repeats within five minutes, so
the repeat is read from Bedrock's prompt cache at about a tenth of the input price (a write costs about 1.25 times
the input). Only Claude 4 and later models get points (`shared/converse.py` `supports_prompt_cache`; the stream's
`supportsPromptCache`; the engineering harness's `CACHE_POINTS`); any other model is sent the same text without them.
Bedrock caches nothing under about 1,024 tokens, and a request holds at most four points. Each call logs
`cache_read_tokens` and `cache_write_tokens` on its `[BEDROCK] Usage` line (the stream and the harness: their usage
lines).

A point goes only where a later call is expected to read the same prefix within five minutes: a write that is
never read costs a quarter more than sending the text uncached. A cached prefix is read only when everything before
it (tools, system prompt, earlier messages) is the same bytes, so content several calls share goes first.

`shared/converse.py` takes a `cache_prefix`: the large, repeated part of the user prompt, sent first with a point
after it, then the part that varies (`user_content`). A prefix under 4,096 characters, or a model without points, is
sent joined to the prompt in one block, the same bytes. With the point after the system prompt and the one a
continuation puts after the answer so far, a call holds at most three.

Measured live (DEMO-3, 2026-12-31, 12 PR/FAQs and 3 PRDs in 25 minutes) before these rules: each PR/FAQ's first step
(`customer_thinking`, one call of about 73,000 tokens) wrote its whole prompt and never read it (876k written, 0
read), and each writing step wrote the same ~2,000-token evidence behind its own system prompt, so no later step read
it. The chain cost 1.62M input-token equivalents against 1.40M uncached. Over the week to 2027-01-01 a chain step's
first call continued in about 6 % of steps and 1 of 32 first continuations went on, under the break-even of about
28 % (0.25x written against 0.9x saved); the rules below bring the same chain to about 1.35M.

| Site | What is cached | Expected reuse |
|---|---|---|
| Every Python call with a system prompt (`shared/converse.py`) | the system prompt (a point after it) | the same prompt within 5 minutes, when it is long enough |
| Continuations (`converse_detailed`, `continuation_messages`) | from the second continuation on, the prompt and the answer so far (the first continuation has no point: live, 1 of 32 went on) | each later continuation of a long answer (the prototype build's) |
| The writing steps of one PR/FAQ (`shared/document_writer_brief.py`, the agents' evidence block; `chain_step_request`) | the shared documents, first in the request: a step's own system prompt follows them, in the same words, ahead of its prompt (when the documents are long enough to cache) | the second and third writing steps read what the press release wrote; their continuations |
| The agents' persona panel (`agents/persona_panel/handler.py`) | the brief and the artifact, one system prompt for the panel, each persona's description after the artifact | every persona after the first (the first runs alone, so the others read its write) |
| The assistant (`lambda/stream`, `converse-stream.ts`) | the tool specs, the static system prompt, the history, and from the second tool round on the round's tool results (`cacheTail`) | follow-up questions; every later tool round of a run |
| The engineering harness (`engineering/runtime/harness/caching.py`) | the tools and system prompt, the last two user messages | every turn of a session (no change in 8.00.00 FIN) |

Left without a point on purpose (a write would cost more than it saves): a chain step no other step shares a prefix
with (`customer_thinking`, the PRD's analysis steps, persona generation: one call each, its empty-answer retry and
first continuation rare), a PRD's upstream PR/FAQ and evidence (read by its one writing step only:
`shared_prefixes_only` puts them back in that step's prompt, the same bytes), the AI judge and the final review (one call
per gate or run, its prompt not repeated), the prototype build (one call of up to 64,000 output tokens; a
second continuation caches it), and one-shot calls (enrichment of one review, memory extraction of one session,
form drafts and reports, research steps, whose prompts change from step to step). Their system prompts still carry
the system point.
