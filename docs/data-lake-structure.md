# Data Lake Structure

The platform keeps every ingested item twice: the raw item as a JSON file in S3, and the enriched
item in DynamoDB. DynamoDB also holds the pre-computed metrics, settings, projects, jobs, assistant
conversations and the state of the other features. This document is for operators and developers
who need to find, inspect or repair stored data: the S3 layout, the tables and their keys, the
Data Explorer, the S3 import bucket and what is retained. How items get there is in
[Processing Pipeline](processing-pipeline.md).

## S3 Raw Data Structure

Raw feedback (the bronze layer, `raw/`) keeps history: nothing under it is ever overwritten or
expired. It is partitioned by source and date (a plugin item's own `created_at`, or the archive time
when it has none; the ingest date for an API-side upload), with ONE folder per item holding every
version of it:

```
s3://voc-raw-data-<account>-<region>/
└── raw/
    └── {source_platform}/
        └── {year}/{month}/{day}/
            ├── {item_stem}/{sha16}.json   ← one object per distinct content (current layout)
            └── {item_stem}.json           ← legacy single object, written before that
```

Example paths:

```
raw/webscraper/2026/01/08/abc123def456/3f9a0c1d2e4b5a67.json
raw/webscraper/2026/01/08/abc123def456/8b1e2f3a4c5d6e7f.json   ← the same review, edited at the source
raw/webscraper/2025/11/02/abc123def456.json                    ← a legacy object, left as it was
```

- `{item_stem}` is the item's source id when it is filename-safe and at most 64 characters, else
  `h.<sha256 of the id>` (`shared/archive_keys.py`). A plugin item without an id uses a hash of its date,
  text and URL (`plugins/_shared/raw_archive.py`); an API-side item without one uses `noid-<sha16>`.
- `{sha16}` is the first 16 hex characters of the SHA-256 of the canonical JSON (sorted keys) of the
  item's CONTENT: `{"raw_content", "raw_item"}` for a plugin, the queued message without `s3_raw_uri`
  for an API-side writer. No timestamp is hashed, so ingesting identical content again maps to the
  same key and writes nothing new; changed content is a new object next to the old one.
- Every write sends `If-None-Match: *` (`lambda/shared/raw_versions.py`, the one helper every raw
  writer uses). S3's 412 means "this content is already archived" (the writer returns that object's
  URI); a 409 (a concurrent write of the same key) is retried once.
- A correction of a stored item (a confirmed CSV dataset update, [csv-import.md](csv-import.md))
  writes the new version into the stored item's own folder (for a legacy `{item_stem}.json`, the folder
  `{item_stem}/` next to it), and the item's `s3_raw_uri` points at the newest version.
- Legacy objects stay where they are; every reader (category reprocess reads `s3_raw_uri`) and the
  erasure handle both layouts.

Every new raw object carries S3 user metadata `connector` and `connector-version`: the plugin id and
its manifest `version` for an ingestor (`webhook_<plugin>` for a webhook), or the API writer
(`manual_import`, `csv_upload`, `json_upload`, `feedback_form`, `feedback_form_import`, `feature_requests`,
`email_intake`, `data_explorer`, `processor`) and the platform release (`APP_VERSION`). A source whose PII policy is
`redact` or `summary_only` keeps no raw copy ([source-policies.md](source-policies.md)).

### Every ingested source has a raw copy

| Writer | Where | What | Connector |
|---|---|---|---|
| Plugin ingestors and webhooks | `raw/<source>/…/<item>/<sha16>.json`; an ingestor's run in a workspace (multi-workspace, [multi-workspace.md](multi-workspace.md)) under `ws/<ws>/raw/<source>/…` | The mapped item and the payload received (`raw_content`): the App Store RSS entry, the Google Play review, the scraped review element's outer HTML or the JSON-LD `Review` object, the import file's row, the GitHub issue/comment. Bounded at 256 KB, cut with a marker (`plugins/_shared/raw_source.py`) | `<plugin>` / `webhook_<plugin>` |
| Feedback forms (`POST /feedback-forms/{id}/submit`) | `raw/feedback_form/…/<feedback id>/<sha16>.json` | `{form_id, submission}`: the body as the widget sent it, before the source policy | `feedback_form` |
| Form response import (`POST /feedback-forms/{id}/import`) | One JSON per row when the `feedback_form` profile sets a retention period; with allow and no period, the whole file once, `raw/feedback_form/import/<form id>/<run id>.<ext>` | The rows, or the file as uploaded | `feedback_form_import` |
| Manual import (paste, `/scrapers/manual/csv-upload`, `/scrapers/manual/json-upload`) | One JSON per review when the source sets a retention period; with allow and no period, the whole request, `raw/manual_import/<y>/<m>/<d>/<job id>.json`, `raw/csv_upload/…/<job id>.csv` or `raw/json_upload/…/<job id>.json` | The reviews, or the request as received | `manual_import`, `csv_upload`, `json_upload` |
| Feedback boards ([feature-requests.md](feature-requests.md#raw-copies)) | `raw/feature_requests/…/<request id \| support id>/<sha16>.json` | A request on create and every content edit; a +1 on create and every edit. Not queued into `voc-feedback` | `feature_requests` |
| Email inbox ([email-intake.md](email-intake.md#raw-copies)) | `raw/email_intake/…/<item id>/<sha16>.eml` | The email as received; filtered mail too, with metadata `drop-reason` | `email_intake` |
| S3 import originals | `raw/s3_import/…/<file stem>/<sha16>.<csv\|json\|jsonl>` (`ws/<ws>/raw/s3_import/…` for a run in a workspace) | The staged file as uploaded, metadata `original-key`; only when the `s3_import` profile keeps whole files (allow, no retention period) | `s3_import` |
| The processor | `raw/<source>/…/<item>/<sha16>.json` (the processing day) | A message's inline `raw_data`, when its producer's archive write failed (`lambda/shared/raw_fallback.py`) | `processor` |

Each copy is written only when the source's profile permits one (strict read: an unreadable profile
writes nothing); the feedback form and board copies also need an admin-saved profile for their source, by design: they
hold respondents', reporters' and supporters' addresses, so without that profile they are replayed from their stored
form only (TENETS.md D3, privacy over a raw replay). A
failed write is logged, never a lost item (`lambda/shared/raw_copy.py`). An upload or run in a workspace writes
the same keys under `ws/<ws>/raw/`. Whole-file copies (an import file, a mail) are deleted by a whole-source
erasure of their source, except a workspace's S3 import originals (`ws/<ws>/raw/s3_import/`), which are only
listed for review (IAM denies their delete, `DenyWorkspaceImportOriginalDeletes` in
`lib/stacks/retention-worker.ts`). Since 8.00.00 an erasure by a value rewrites a whole file it reaches without the
erased records, a new version, the old ones deleted ([source-policies.md](source-policies.md#whole-files)); the one
exception to "never overwritten", carried out by voc-retention alone for an erasure (TENETS.md D5). An email's copy
also goes with its item (its `s3_raw_uri`).

The raw envelope written by ingestors and webhooks (`plugins/_shared/raw_archive.py`) is:

```json
{
  "item_id": "abc123def456",
  "source_platform": "webscraper",
  "connector": {"id": "webscraper", "version": "1.0.0"},
  "content_sha16": "3f9a0c1d2e4b5a67",
  "ingested_at": "2026-01-08T10:30:00Z",
  "partition_date": "2026-01-08",
  "raw_content": "Original API response (optional)",
  "raw_item": {
    "id": "original_source_id",
    "text": "The feedback content",
    "rating": 4.5,
    "created_at": "2026-01-07T15:00:00Z",
    "url": "https://source.example/review/123",
    "author": "Example reviewer"
  }
}
```

The bucket is versioned and KMS-encrypted. Ingestor roles may only put objects under `raw/` and each
workspace's `ws/<ws>/raw/` (a run in a workspace archives there, [multi-workspace.md](multi-workspace.md)):
they cannot read or delete. Only `voc-retention` deletes raw objects, for an opt-in per-source retention
period or an erasure request ([Source policies → Retention and erasure](source-policies.md#retention-and-erasure)):
the deployment's erasures and retention windows in `raw/` and `silver/`, and in `ws/<ws>/raw/` and
`ws/<ws>/silver/` for an erasure by email or a retention window; a workspace's own erasure job reaches only its
own `ws/<ws>/` (a whole-source one sweeps `ws/<ws>/raw/<source>/` and `ws/<ws>/silver/<source>/`).
`voc-workspace-delete` removes every version under a deleted workspace's `ws/<ws>/`. The bucket policy
denies every PutObject under `raw/`, `silver/`, `ws/<ws>/raw/` and `ws/<ws>/silver/` that does not send
`If-None-Match` (statement `DenyRawWritesWithoutIfNoneMatch`, `lib/stacks/core-buckets.ts`; the patterns pin
`<ws>` to one id, `ws_` and 26 `?`, because IAM's `*` also matches `/`), so no writer, ours or a custom
out-of-band one, can overwrite a raw object; a CopyObject into `raw/` is refused too. The Data Explorer
(admin-only) can create a new object but refuses (409) to overwrite an existing key under `raw/`.

No lifecycle rule expires anything under `raw/` or `silver/`, current or noncurrent. Only the prefixes below
expire, current and noncurrent versions alike (`lib/stacks/core-buckets.ts`); every other prefix keeps its old
versions, and the code that deletes a workspace artifact removes every version itself
(`lib/utils/workspace-object-deletes.ts`):

- `scratch/`, the research and document workflows' working copies: after 2 days;
- a voice session's scratch (`scratch/voice/<session>/`, `ws/<ws>/scratch/voice/<session>/`, by its
  `voc-scratch=voice` tag): after 2 days;
- a workspace export (`ws/<ws>/exports/`, by its `voc-export=true` tag): after 10 days, its noncurrent version
  1 day later;
- with the engineering agents (on unless `-c engineeringAgents=false`), the repository caches under
  `engineering/` (`ENGINEERING_CACHE_PREFIX`): after 30 days, the noncurrent version 1 day later.

The bucket policy refuses each tag outside its own prefixes, so neither tag rule can reach `raw/` or `silver/`.
Abandoned multipart uploads are aborted after 7 days and expired delete markers removed. The bucket is kept
when the stacks are deleted (`protectData`, the default); under `-c protectData=false` deleting the stack
empties the bucket (every version) and deletes it; back up first
([Deployment → Teardown](deployment.md#teardown-with--c-protectdatafalse-back-up-first)).

### Quarantine (`quarantine/`, 8.00.00)

A plugin ingestor drops a message SQS keeps refusing as malformed on its third refused run in a row when its source
keeps no raw copy ([Plugin architecture](plugin-architecture.md)). A **redact** source's message is first kept here,
as the source policy left it (already redacted: the only copy that ever existed); a **summary-only** source's never
is (that policy stores derived fields only). `lambda/shared/quarantine.py`:

```
quarantine/{source stem}/{YYYY}/{MM}/{DD}/{item stem}/{sha16}.json      (ws/{ws}/quarantine/… for a run in a workspace)
  {version, quarantined_at, source_platform, item_id, refused_code, message}
```

The stems are the collision-free ones of `lambda/shared/archive_keys.py`, the day the day it was kept. Write-once (the
bucket's policy refuses a write without `If-None-Match`, as under `raw/` and `silver/`), never expired by a lifecycle
rule, read-only in Data explorer. Deleted only by voc-retention's `quarantine` phase
(`lambda/jobs/retention/quarantine.py`: a source's retention window by the key's day, an erasure by any field, a
whole-source erasure, every version) and, under a deleted workspace's `ws/{ws}/`, by its hard delete. A workspace's
export carries its own.

### Silver history (`silver/`)

A processed feedback item (`voc-feedback`, the Silver tier) changes in place when a person corrects it, a
source sends a newer copy or a reprocess re-derives it. Before such a change is written, the item **as it was**
is written to the raw bucket (TENETS.md D1, `lambda/shared/silver_provenance.py`; since 8.00.00 first, and a change
whose version cannot be written is not made). A change its condition then refuses (a concurrent edit, a manual
correction that won, an item gone) leaves that version: a true copy of a state the item held, kept before a change
that did not land; the item's own `updated_by` / `change_reason` say which change did:

```
silver/{source_platform}/{feedback_id}/{YYYYMMDDTHHMMSSffffffZ}-{sha8}.json      (ws/{ws}/silver/… in a workspace)
  {item, actor: {sub, kind}, reason, changed_fields, kept_at, redacted?: {fields, stamp}}
```

One version is not a true copy, by the owner's decision (8.00.00; TENETS.md tenet 6 over D1): the one the
processor's `pii_check` recheck keeps when it redacts more. Its `item` holds the stricter texts in the fields the
recheck changes, so no history keeps a name or address the check found; every other field is the item as it was
(its `pii_check: pending` mark and its earlier stamp included). The version still records that the change happened:
`reason` `pii_check`, the actor `system`, `changed_fields`, and `redacted` with those fields and the change's own
stamp (`updated_by`, `updated_at`, `change_reason`, the values the item then carries). A recheck that finds nothing
new keeps a true copy with no `redacted` (`lambda/shared/silver_provenance.py` `SilverRedaction`,
`lambda/shared/pii_recheck.py`).

The versions OTHER changes kept while the item was marked are redacted too (the owner's decision of 2026-12-27; tenet
6 over D1). Each is checked strictly on its own text: a version may hold a text the recheck never read (an older
summary, an earlier text, a title edited since). A marked item records when it was first marked, `pii_pending_since`
(set with the mark, kept while it stands, removed by the recheck with it). A recheck that redacts more asks
`voc-retention`, the one role allowed to change `silver/`, with one message on the Silver rewrite queue,
`voc-pii-silver-rewrite`, after its own version and before its update. The request carries the item, the window
(`pii_pending_since` to the moment of the request), the fields the recheck changed and its stamp, and no text
(`lambda/shared/pii_silver_rewrite.py`). The processor may send to that queue alone and may not invoke `voc-retention`
(the 8.00.00 review: an invoke's payload can name any mode, an erasure or the daily window too). The queue
(CMK-encrypted, TLS only, pay per use; `lib/stacks/retention-rewrite-queue.ts`) delivers one message at a time to
`voc-retention`, which runs nothing but the rewrite from it: a message naming any other mode, or that is no JSON
object, is refused, logged by its mode alone, counted on the retention runs' alarm (`RetentionRunFailed`, error type
`QueuedModeRefused`) and dropped (`lambda/jobs/retention/rewrite_queue.py`). A delivery the worker fails on an error
it does not catch returns to the queue; after five receives (a throttled delivery counts as one) it goes to
`voc-pii-silver-rewrite-dlq`, which alerting watches (`pii-silver-rewrite-dlq`; a DLQ redrive sends it back). The worker's
`pii_silver_rewrite` mode (`lambda/jobs/retention/silver_redaction.py`) then works through the item's folder, one try
at a time:

- it finds the recheck's own version (its `redacted` stamp) and takes its stamp;
- it picks each version kept in the window that holds the item marked `pii_check: pending` and has no `redacted` yet;
- it runs the recheck's own strict redaction over each picked version's own item (`lambda/shared/pii_recheck.py`
  `rechecked_fields`): every text field the source policy redacts (the text, the title, every metadata string and the
  enrichment's derived texts: the translation, the summary, the hypothesis, the quote, the persona's name), through
  the patterns and Amazon Comprehend and, for a source whose profile turns on `pii_llm`, the enrichment model. That
  model is the enrichment surface's built-in one (Haiku 5.5), pinned: the worker's role holds that line's grant alone,
  not the admin's pick for the surface. It never copies the recheck's texts. A version whose check fails (Comprehend
  or the model, or the entity pass off) is left as it was, never rewritten from the patterns alone; a version the
  check changes nothing in stays as it was kept;
- it writes the try's record first: one tombstone row, `AUDIT#tombstone#{source}` /
  `[{ws}#]{feedback_id}#pii_silver#{stamp}#{try}`, with the fields its checks changed, the window, the number of
  versions it rewrites and how many it left, never content;
- for each version its check changed, it writes a NEW object under the same time (`If-None-Match`, its digest the new
  body's). The body is the version's own, with its own redacted texts in the fields the check changed and
  `redacted: {fields, stamp}` naming those fields, the shape above. It then deletes every version of the old object.

The history keeps one redacted version per change. The versions before the window (the one the marking change kept is
the item before its mark), the recheck's own and any later one stay as they were. A repeat of the request rewrites
nothing more. A version left and a failed try wait and ask again, up to 6 tries, then fail the invocation (its
`Errors` and the worker's failure record). The checks are pay per use: one Comprehend `DetectPiiEntities` call per
text in a language it reads, and for a `pii_llm` source one model call per other language, per version.

- **Who writes it, and why** (`reason`): `PUT /feedback/{id}/category` (`category_edit`),
  `PUT /feedback/{id}/dimensions` (`dimensions_edit`), `PUT /data-explorer/feedback` (`data_explorer_edit`),
  the processor for an issue-tracker refresh (GitHub issues, `source_update`) and a confirmed CSV correction
  (`csv_correction`), the processor's owed name and address check of a live record (`pii_check`, 8.00.00: the item
  as it was with the stricter texts already in the fields the check changes, and `redacted`, above; [Source
  policies → PII handling](source-policies.md#pii-handling-at-ingestion)), and the category reprocess worker
  (`reprocess`).
  `actor.kind` is `user`, `admin`, `agent`,
  `mcp`, `plan` (a plan step acting for its approver: `sub` is the approver's, and since 8.00.00 `plan_id` names the
  plan) or `system` (the queue; `lambda/shared/delete_audit.py` `actor_from_event`, `lambda/shared/actor_stamp.py`).
- **Write-once and kept forever**, like `raw/`: every put sends `If-None-Match: *` and the bucket policy
  denies one without it (`lib/stacks/core-buckets.ts` `APPEND_ONLY_PREFIXES`); no lifecycle rule expires
  anything under it. Only `voc-retention` deletes there (and `voc-workspace-delete` under a deleted workspace's
  `ws/<ws>/`): every version of an erased or expired item goes
  with it ([Source policies → Retention and erasure](source-policies.md#retention-and-erasure)), and (8.00.00) the
  old versions of a pending window's versions once their redacted copies are written (above).
- **An erasure reaches a replaced value** (8.00.00). A CSV correction that replaces an item's `author`, address or
  `csv_row_id` names the field on the item (`replaced_person_fields`); an erasure by that field deletes every version
  of each kept file whose item holds the erased value, the item itself staying
  ([Source policies](source-policies.md#retention-and-erasure)).
- **The same data protection as the item.** A kept version is a copy of the Silver row, which is already
  policy-applied: for a `redact` or `summary_only` source it holds only what the item held (redacted text,
  or the summary and no customer words), never more.
- **No change without it** (8.00.00). A failed put is logged (no content), counted (`SilverVersionFailures`,
  namespace `VoC`) and the change is not made: an edit (`PUT /feedback/{id}/category`, `…/dimensions`,
  `PUT /data-explorer/feedback`) answers its 500 ("Could not keep this review's history, so nothing was changed.
  Please retry."), the processor's message fails and SQS retries it (then the processing DLQ), and a reprocess job
  counts the review `failed` and leaves it as it was.

Every changed item also carries who changed it: `updated_by {sub, kind}`, `updated_at`, `change_reason`.
A client reads `updated_by.kind` only: the API's response sanitiser and the assistant's source cards drop
the `sub` (`shared/category_override.py`).

Every enriched item says how it was made (TENETS.md D2): `pipeline_version` (the app release, env
`APP_VERSION`), `enrichment_mode` (`llm`; `defaults` when the model call failed and the fallback values were
stored; `source_update`; `reprocess_processed` / `reprocess_raw` /
`reprocess_dimensions`), `enriched_at` and `llm_metadata {model_name, requested_model, prompt_version,
latency_ms, error?}`. `model_name` is the model that answered (after a capacity fallback it differs from
`requested_model`). `prompt_version` is pinned to a digest of the enrichment prompts
(`shared/test/test_prompt_version_pin.py`): a prompt change without a bump fails the tests. A person's edit leaves these as they were and stamps `updated_by` / `updated_at` / `change_reason`
instead (which values a person set is `category_source` / `dimension_sources`). Items stored
before 6.03.00 have no `pipeline_version` / `enrichment_mode`, and their `prompt_version` reads `1.0.0`.
That is by design (8.00.00): they are kept as stored, never backfilled (D1), and an absent
`pipeline_version` or `enrichment_mode` means "stored before 6.03.00". The catalogue says so
(`GET /feedback/catalogue`, [data-catalogue.md](data-catalogue.md)).

Other prefixes in the same bucket (`RAW_BUCKET_WORKSPACE_PREFIXES`, `lib/stacks/core-buckets.ts`) hold persona
avatars (`avatars/<persona_id>/<digest>.<ext>`, new per image; older ones `avatars/<persona_id>.<ext>`;
`lambda/shared/avatar.py`), company context and design-system files (`company-context/`),
the engineering agents' repository caches (`engineering/`), the Documents Library (`library/`), memory imports
(`memory-imports/`), project uploads and extracted product context (`projects/`), generated prototype assets
(`prototypes/`) and workflow working copies (`scratch/`). A workspace's own objects are under `ws/<ws>/` with the
same layout, plus its `exports/`. The engineering agents' run objects are in a bucket of their own,
`voc-eng-workspace-<account>-<region>`: write-once (`DenyWorkspaceWritesWithoutIfNoneMatch`), nothing expires.

A project's product sources (the Product tab, [project-workspace.md](project-workspace.md)) sit under
`projects/<project_id>/product_docs/` (`ws/<ws>/projects/<project_id>/product_docs/` for a workspace's project,
once the deployment runs with `workspacesNative` on, [multi-workspace.md](multi-workspace.md#upgrading)):

| Key | Holds | Read by |
|-----|-------|---------|
| `raw/<doc>.<md\|txt\|png\|jpg\|gif\|webp>` | A Markdown, text or image upload | The S3-triggered product-doc extractor (`lambda/product_doc_extractor/`) |
| `source/<doc>.<pdf\|docx\|pptx>` | A PDF, DOCX or PPTX upload, at most 25 MB | The projects API's assist twin (`lambda/shared/product_source_worker.py`, through `shared/library_extract.py`); outside the extractor's `raw/` keys and its `ws/` suffix rules, so it never reads one |
| `extracted/<doc>.txt` | Every source's text: an upload's, a link's page (one public https page, never crawled) and typed or spoken answers (no upload of their own) | PRD / PR-FAQ generation, an extract, retention and an erasure; a source's delete removes it with every version of its upload |

A project's delete removes the whole `product_docs/` folder. `schemas/project-keys-cases.json` pins each key.

## DynamoDB Tables

All tables use on-demand capacity and customer-managed KMS encryption, with point-in-time recovery on every
table but `voc-idempotency` (`lib/stacks/core-stack.ts`). Physical names are
`[<deploymentPrefix>-]<base>-<account>-<region>`. A workspace's data rows sit in the same tables, their partition
keys prefixed `WS#<ws>#` ([multi-workspace.md](multi-workspace.md)).

| Table (base name) | Primary key | Purpose |
|-------|-------------|---------|
| `voc-feedback` | `pk=SOURCE#<source_platform>`, `sk=FEEDBACK#<id>` | Processed feedback and enrichment (`WS#<ws>#SOURCE#…` for a workspace's item). Since 8.00.00 the key names the source alone; an item stored before under `SOURCE#<brand_name>` is copied to it by the re-key ([the feedback key](#the-feedback-key-and-its-re-key-80000)). Its stream (new and old images) feeds the aggregator |
| `voc-aggregates` | `pk`, `sk` | Daily metrics, settings, logs, form configs, source and scraper runs, prioritization rows, ballots and voting sessions |
| `voc-watermarks` | `source` (`<plugin_id>#<key>`; `WS#<ws>#<plugin_id>#<key>` for a run in a workspace, [multi-workspace.md](multi-workspace.md)) | Per-source ingestion progress, and the email inbox's thread and dedupe rows (`ttl`) |
| `voc-projects` | `pk`, `sk` | Project metadata, personas, artifacts, the product description, its sources, proposals and extract lock (`PRODUCT_CONTEXT`, `PRODUCT_DOC#`, `PRODUCT_PROPOSAL#`, `PRODUCT_EXTRACT`, below), document comments and review links, global MCP tokens (`MCPGTOKEN`), and managed-version state |
| `voc-jobs` | `pk=PROJECT#<id>` (a project's jobs) or `ASSIST#<sub>` (an assist outside a project), `sk=JOB#<id>` | Long-running research and generation jobs, and assist jobs (`lambda/shared/assist_jobs.py`) |
| `voc-conversations` | `pk=USER#<subject>` (`WS#<ws>#USER#<subject>` in a workspace), `sk=CONV#<id>` | Per-user AI assistant sessions (`kind=assistant`; `messages_json`/`page_json`/`pending_json` JSON strings, `message_count`, item kept under ~350 KB) and legacy chat records (native `messages` list); current writes do not set TTL. `WS#<ws>#CONVERSANTS` / `<sub>` lists who has conversations in a workspace, for its export and delete. The index `gsi1-by-kind-updated-at` is the memory scanner's read; since 8.00.00 an assistant conversation also carries `scope_kind` (`assistant`, `WS#<ws>#assistant`), the key of the sparse, keys-only `gsi2-by-scope-kind-updated-at`, the leadership view's per-scope count ([leadership-view.md](leadership-view.md)) |
| `voc-idempotency` | `id` | Processor and aggregator retry claims |
| `voc-memory` | `pk`, `sk` | Company and personal memory ([memory.md](memory.md)) |
| `voc-agents` | `pk`, `sk` | Agents, workflows, runs and assistant plans ([autonomous-agents.md](autonomous-agents.md)) |
| `voc-engineering` | `pk`, `sk` | The engineering agents' run boards, conversations and knowledge packs ([autonomous-engineering.md](autonomous-engineering.md)); created unless `-c engineeringAgents=false` |
| `voc-radar` | `pk`, `sk` | Other brands' reviews, kept out of your own metrics ([radar.md](radar.md)) |
| `voc-participants` | `pk`, `sk` | People to ask for feedback, lists and asks ([participants.md](participants.md)) |
| `voc-feature-requests` | `pk`, `sk` | Feedback boards and their requests ([feature-requests.md](feature-requests.md)) |
| `voc-workspaces` | `pk`, `sk` | The multi-workspace control plane ([multi-workspace.md](multi-workspace.md#control-plane)): workspaces (`WS#<ws>` / `META`), members (`WS#<ws>` / `MEMBER#<sub>`, mirrored in `USER#<sub>` / `WS#<ws>`), slugs (`SLUG#<slug>`), the platform console's listing (`WORKSPACES`), each workspace's enabled plugins (`PLUGIN#<plugin>` / `WS#<ws>`), a workspace form's lookup row (`FORM#<id>` / `META`: its `workspace_id`, read by the form's public routes), the member notice's daily guard (`WS#<ws>` / `NOTICE#<sub>`, `ttl`), a hard delete's job row (`WSDELETE` / `<ws>`) and the audit rows (`AUDIT#WS#<ws>`, `AUDIT#workspace-deletes`). No invite rows are written: membership is immediate ([multi-workspace.md](multi-workspace.md#invites)). The workspaces API writes it, each change audited first. Narrower writers: the users API removes a deleted user's memberships before the account, `voc-retention`'s erasure by email removes `email` and `name` from the person's `MEMBER#` rows after a tombstone, and `voc-workspace-delete` removes a deleted workspace's rows ([multi-workspace.md](multi-workspace.md#export-and-delete)). The plugin ingestors Query their own `PLUGIN#<plugin>` partition for the tick's fan-out, and every writer of a workspace's data (ingestors, webhooks, the processor, the aggregator) reads its `META` status first (`pk`, `sk`, `status` only), so nothing is written to a workspace that is not `active` |

### Feedback table indexes

| Index | Partition key | Sort key | Use case |
|-------|---------------|----------|----------|
| `gsi1-by-date` | `gsi1pk = DATE#<processing date>` | `gsi1sk = <processing timestamp>#<id>` | Date-window queries |
| `gsi2-by-category` | `gsi2pk = CATEGORY#<category>` | `gsi2sk = <sentiment score>#<timestamp>` | Category queries |
| `gsi3-by-urgency` | `gsi3pk = URGENCY#<urgency>` | `gsi3sk = <timestamp>` | Urgent-item queries (slim projection) |
| `gsi4-by-feedback-id` | `gsi4pk = FEEDBACK#<id>` | — | Direct lookup independent of source partition |
| `gsi5-by-channel` | `gsi5pk = CHANNEL#<source_channel>` | `gsi1sk` (processing time) | Channel-filtered lists and metrics; slim projection (`CHANNEL_INDEX_FIELDS` in `lambda/shared/channel_index.py`, `source_channel` included), so a small channel in a big import is read without reading the whole day |
| `gsi6-by-review-date` | `gsi6pk = RDATE#<day the review was written>` | `gsi6sk = <source_created_at>#<id>` | Review-date windows (`date_basis=review`, 8.00.00); keys only: a reader takes the window's keys and reads the rows from the table (`lambda/shared/review_date_index.py`) |

The date index is keyed by when the processor stored the item, not by the review's own date. The review-date index
is keyed by the review's own date: `source_created_at`'s day, held to the processing day (a source date after it is a
source's clock, and such a review sits on its processing day, with its processing time in `gsi6sk`); an item with no
usable `source_created_at` sits on its processing day, as every review-basis read counts it. The processor writes the
two keys and a confirmed CSV correction moves them with the review's date (`shared/csv_updates.py`).

**The review-date backfill.** Items stored before 8.00.00 carry no `gsi6pk`. `cd voc-datalake &&
.venv/bin/python scripts/retention/backfill_review_dates.py` (a dry run; then the same with `--apply`) sets the two keys on
every `FEEDBACK#` item that has none, one conditional UpdateItem each (the item still there, no key yet: safe to
re-run or interrupt; nothing is deleted or created), and then marks each scope it read: `REVIEW_INDEX` / `MARK` in
voc-aggregates for the deployment, `WS#<ws>#REVIEW_INDEX` / `MARK` for a workspace. `--scope all` (the default)
reads the table once and its deployment mark says `all_scopes`, so a workspace with no review yet, or created later,
is ready too; `--scope deployment` or `--scope <ws id>` backfills one scope. It costs one Scan of voc-feedback and one
UpdateItem per item it sets. Until a scope's mark exists (each warm Lambda reads it at most every 5 minutes) its
review-date reads walk the import days through `gsi1-by-date`, exactly as before; an all-time window always does (it
has no first day). Run it once on an existing deployment after deploying 8.00.00, and not while a workspace's hard
delete runs. A deployment created on 8.00.00 or later needs no backfill: its creation writes the deployment's mark
with `all_scopes` (VocCoreStack's `Custom::ReviewIndexBorn`, `lib/stacks/review-index-seed.ts`, Lambda
`voc-review-index-seed`: on the stack's create only, on a voc-feedback no older than the stack, never over a mark
there, never on an update). A workspace's mark goes with
its other rows when it is deleted (`jobs/workspace_delete/sweeps.py`); the deployment's stays with the platform's.

### The feedback key and its re-key (8.00.00)

Since 8.00.00 the base table's key names the source alone: `SOURCE#<source_platform>` (`WS#<ws>#SOURCE#<source_platform>`
for a workspace's item), built in one place, `lambda/shared/feedback_partitions.py` (`item_key`, `source_partition`).
Before, it was `SOURCE#<brand_name, else source_platform>`, and the producers sent the deployment's CDK `brandName`, a
workspace's ingestors included: most of a deployment's items shared one partition, and a workspace's items carried the
deployment's brand in their key and in `brand_handles_matched` (gap G22). The brand is now a label only: a
deployment-wide item keeps the message's `brand_name`; a workspace's run, delivery and stored item carry the
workspace's own brand (Workspace settings → Brand, `WS#<ws>#SETTINGS#brand`, read once a container every 5 minutes,
`lambda/shared/workspace_brand.py`), or none (the item is then labelled with its source).

**Why it moved, measured.** DynamoDB serves at most 3,000 read units and 1,000 write units a second per partition
([AWS: partition key design](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/bp-partition-key-design.html)).
Measured on a live deployment on 2026-12-28: no throttled request on voc-feedback or its indexes in 14 days, 14,553
items. So the re-key is for G22's correctness, not load (gap G23 needs nothing more today). To measure again: CloudWatch's
`AWS/DynamoDB` `ThrottledRequests`, `ReadThrottleEvents`, `WriteThrottleEvents` of voc-feedback and each index (free);
or, in a test deployment loaded like production, `ReturnConsumedCapacity='INDEXES'` on the processor's put and the
readers' queries, summed per partition and second. CloudWatch Contributor Insights shows the hottest keys but is a
fixed monthly charge per rule plus a charge per event, and puts the keys in plaintext outside the table's
customer-managed key: use it only with the operator's go, on voc-feedback alone, for the window, then turn it off
(TENETS.md tenets 6 and 7; [AWS: Contributor Insights billing](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/contributorinsights_HowItWorks.html#contributorinsights_HowItWorks.Billing)).

**The copy.** `scripts/retention/rekey_feedback.py` (dry run by default, `--apply` to write, `--scope all` (default),
`deployment` or one workspace id) puts each item stored under an old key again under its new one, one transaction per
item:

- the copy: every attribute of the original at its new `pk` (the same `sk`), with `rekey_of` (the original's `{pk, sk}`)
  and `rekeyed_at`, written only if no item is there;
- the original: its index keys (`gsi1pk` … `gsi6sk`) removed, since they moved with the copy (no index lists a review
  twice), and `rekeyed_to` (the copy's key) and `rekeyed_at` set, only if it is still as read (no `rekeyed_to` yet, the
  same `updated_at` and `enriched_at`, the same number of linked files).

Nothing is deleted (TENETS.md D1). The aggregator counts neither write (`lambda/shared/feedback_rekey.py`
`is_rekey_write`: a copy's insert, a moved original's change or removal), so no review is counted twice; nor do the
counters' rebuild (`scripts/retention/rebuild_aggregates.py`) and the review-date backfill. Once every item of a scope
is at its new key, the script writes the scope's mark: `FEEDBACK_REKEY` / `MARK` in voc-aggregates for the deployment
(with `all_scopes` after a full run in which every scope finished), `WS#<ws>#FEEDBACK_REKEY` / `MARK` for a workspace.
A scope with a collision (its new key holds another item of the same id: one review stored twice, under two brands, after
a `brandName` change) or an item that changed between the read and the write is left unmarked and the script exits 1,
naming each collided key; a re-run copies what changed, and a collision is the owner's to resolve. A deployment created
on 8.00.00 or later stored nothing under an old key: its review-date mark says `born`
(`lib/stacks/review-index-seed.ts`), which counts as every scope done.

**Running it** (an existing deployment, once, after the 8.00.00 deploy has finished, VocProcessingStack included, and
not while a workspace's hard delete runs; as the operator, with read and write on voc-feedback and voc-aggregates):

```bash
cd voc-datalake
.venv/bin/python scripts/retention/rekey_feedback.py                    # dry run: per scope, what it would copy
.venv/bin/python scripts/retention/rekey_feedback.py --apply            # every scope, then the marks
.venv/bin/python scripts/retention/rekey_feedback.py --scope <ws id> --apply   # or one scope (deployment | <ws id>)
.venv/bin/python scripts/retention/rekey_feedback.py                    # verify: 0 under an old key, every scope marked
```

It costs one strongly consistent Scan of voc-feedback and, per copied item, one transaction of two writes; safe to
interrupt and re-run. Its report line per scope counts the copies this run wrote and its own Scan met again in a later
page apart (`N items read (M of them copies this run wrote)`), never as copies from earlier runs. A deployment moving into `default` may run it before or after the move (the move copies both
rows); after the move, `--scope default` re-keys default if the deployment's mark had no `all_scopes`.

**Until a scope's mark exists** (each warm Lambda reads it at most every 5 minutes; `rekey_done`):

- a point read that finds nothing at the new key looks the review up by its id on gsi4, which lists the copy, never a
  moved original (`live_key`: the processor's duplicate check, an issue's or a CSV row's refresh, the owed PII
  recheck, a skipped duplicate's file links; the processor's role holds a Query of that index alone for it);
- a reader of a source's partition reads the old partition beside the new one, with no moved original and one row per
  `feedback_id` (`scope_partitions`, `read_partitions`: the feedback forms' cards, stats, submissions, Results and
  Compare read `SOURCE#feedback_form` and the form's brand partition);
- every in-place change of a copy is written onto its original too (`mirror_original`, one UpdateItem of the copy's
  attributes, never its index keys): the source updates and CSV corrections, the PII recheck, the feedback edits
  (`PUT /feedback/{id}/category|dimensions`), Data explorer's edit and the category reprocess;
- a Scan reader skips a moved original (the category reprocess, the counters' rebuild, the review-date backfill).

After the mark only the new partitions are read and nothing is mirrored. `voc-retention` erases a review under both keys
whenever it runs: a Scan meets both, and a workspace's walk by index meets the copy, whose `rekey_of` names the original
(one tombstone; the original counted apart, `deleted_rekeyed_originals`). A workspace's hard delete lists the original's
partition through its copy and deletes the workspace's mark. The move into `default` copies a copy and its moved original
with their links under default's prefix. Removing the originals once copied is a delete of stored items: the owner's
later decision, not part of the re-key. Data explorer's DynamoDB browser shows both rows as stored.

gsi4 and gsi5 are keyed on `gsi4pk` / `gsi5pk` (a workspace's item carries `WS#<ws>#…` in every key), not on
`feedback_id` / `source_channel`: an older deployment whose indexes use those re-keys them in steps
([Multi-workspace → Upgrading](multi-workspace.md#upgrading)).

Feedback items do not expire: the table has no TTL and the processor stamps none. Only
`voc-retention` deletes feedback, when a source profile sets `retention_days` or an administrator
requests an erasure ([source-policies.md](source-policies.md)). Deployments that predate this carry a legacy
`ttl` on old items until `scripts/retention/remove_ttl.py --apply` removes it (see [Deployment → Data
Retention](deployment.md#data-retention-nothing-is-ever-deleted)). Category corrections
(`category_source='manual'`, `category_override`) and reprocessing (`category_source='reprocess'`) update
items in place; see [Categories](categories.md).

### Aggregates table

The index `gsi1-by-metric-type` (`metric_type`, `pk`) finds the metric partitions of one kind,
such as every source or persona counter. The index `gsi2-by-workspace-counter` (`ws_counter`, `pk`,
keys only, sparse) finds every counter partition of one workspace: the aggregator sets `ws_counter` =
`WS#{ws}#COUNTERS` on each workspace counter it writes, which writes the index once per new row and never on an
increment, and the workspace's hard delete reads it, so no counter outlives the workspace whatever its items. Since
8.00.00 a deployment's counter rows carry `ws_counter` = `COUNTERS` (the watermark row `METRIC#meta` none), so the
aggregates rebuild lists them there instead of scanning the table; voc-retention's layout backfill stamps the rows
written before (step `deployment_counters`, `lambda/jobs/retention/layout_backfills.py`). Common key families include:

| Key pattern | Purpose |
|-------------|---------|
| `METRIC#*` | Pre-computed daily counters and averages |
| `METRIC#meta` / `earliest_date`, `data_version`, `config_version` | Earliest-data watermark used by all-time (`days=0`) windows, and the cache version counters ([caching.md](caching.md)); a workspace's own under `WS#{ws}#METRIC#meta` |
| `SETTINGS#*` | Brand, categories (with product and owners), dimensions, source profiles and model configuration |
| `CATEGORY_ACCESS` / `USER#<sub>` | Which categories and sources a user may see (no row = all) |
| `JOB#category_reprocess` / `rp_<hex>` | Category reprocess jobs; a workspace's `WS#<ws>#JOB#category_reprocess` (+ `LOCK`, one live job per workspace) |
| `JOB#erasure` / `er_<hex>`, `SRCLOCK#<source>`, `AUDIT#retention` | Erasure jobs, the whole-source erasure lock and the retention audit trail; a workspace's erasure jobs `WS#<ws>#JOB#erasure` (+ `LOCK`) |
| `WS#<ws>#JOB#export` / `ex_<id>`, `LOCK` | A workspace's export jobs, one live at a time (`lambda/shared/export_jobs.py`) |
| `WS#<ws>#PLUGIN_CONFIG` / `<plugin>`, `WS#<ws>#PLUGIN_CONFIG#HISTORY` | A workspace's scraper and connector lists, and every list a save replaced (kept, no TTL; `lambda/shared/plugin_configs.py`) |
| `WS#<ws>#WATERMARK_KEYS` / `<plugin>#<key>` | The keys of a workspace's `voc-watermarks` rows, so its hard delete finds them without a Scan |
| `WS#<ws>#EMAIL_SENDER_KEYS` / `email_intake#sender#<hash>#<day>` | The keys of a workspace's email senders' counter rows (8.00.00), listed apart so an erasure's delete there reaches no other plugin's listing; the hard delete reads both |
| `AUDIT#platform-admins` / `<iso>#<random>` | Every grant and revoke of the `platform-admins` group (kept, no TTL; written only by the users API, [multi-workspace.md](multi-workspace.md#control-plane)) |
| `LOGS#validation#<source>`, `LOGS#processing#<source>` | Validation and processing logs (7-day TTL); a workspace's under `WS#<ws>#LOGS#validation#<source>` and `WS#<ws>#LOGS#processing#<source>`, which `GET /logs/*` reads with `X-Workspace-Id` ([multi-workspace.md](multi-workspace.md)) |
| `FEEDBACK_FORM` | Feedback-form configuration and statistics: each form (`FORM#<id>`), its revision snapshots (`FORMREV#`), its stored AI summaries (`FORMREPORT#`), its daily funnel counters (`FORMFUNNEL#`, kept) and per-visit dedupe rows (`FORMSESSION#`, 7-day TTL), and the AI drafts' hourly counters (`FORMDRAFT#`, 2-day TTL); a workspace's `WS#<ws>#FEEDBACK_FORM` ([feedback-forms.md](feedback-forms.md)) |
| `FEEDBACK_FORM_TEST` / `<form id>#<created_at>#<response id>` | The forms' tagged test responses, apart from the forms so voc-retention's delete reaches them alone ([source-policies.md](source-policies.md)); a workspace's `WS#<ws>#FEEDBACK_FORM_TEST` |
| `SOURCE_RUN#<source>` / `<execution id>` | Manual and reprocess runs of a plugin ingestor (`WS#<ws>#SOURCE_RUN#<source>` for a run in a workspace) |
| `SCRAPER_RUN#<scraper id>` | Scraper run state (`WS#<ws>#SCRAPER_RUN#<scraper id>` in a workspace) |
| `WEB_REVIEWS#METHODS` / `<domain>` | Which method reads each review site, learned by the web_reviews plugin's `auto` runs (no review content; [web-reviews.md](web-reviews.md#learning-which-method-works)); a workspace's own `WS#<ws>#WEB_REVIEWS#METHODS`, swept by its hard delete, not exported |
| `CIRCUIT#<plugin>` / `TRIPPED`, `FAILURES#<plugin>` | Plugin circuit breaker ([plugin-architecture.md](plugin-architecture.md#circuit-breaker)); a run in a workspace keeps `WS#<ws>#CIRCUIT#<plugin>` and `WS#<ws>#FAILURES#<plugin>` |
| `IMPORT_RUN`, `IMPORT_RUN#<run id>` | Import history (kept, no TTL; rows from earlier releases keep their 90-day TTL, [import-history.md](import-history.md)); an S3 import run in a workspace writes `WS#<ws>#IMPORT_RUN` and `WS#<ws>#IMPORT_RUN#<run id>` |
| `PRIORITIZATION` / `ROW#<id>` | Prioritization rows ([prioritization.md](prioritization.md)) |
| `PRODUCTX#PROJECT#<project_id>#LAST` / `LAST`, `PRODUCTX#PROJECT#<project_id>#<YYYY-MM-DD>`, `PRODUCTX#USER#<sub>#<YYYY-MM-DD>` / `COUNT` | The product extract's limits: a project's last extract (`last_ms`, its time in milliseconds: at most 1 in any rolling 60 s) and its extracts of a UTC day (at most 10), and a person's of a UTC day across projects (at most 20), the three counted together or not at all; 2-day TTL. A workspace's under `WS#<ws>#PRODUCTX#…` |
| `PRODUCTURL#PROJECT#<project_id>#<YYYY-MM-DD>`, `PRODUCTURL#USER#<sub>#<YYYY-MM-DD>` / `COUNT` | The product sources' link reads of a UTC day (an add or a refresh): a project's (at most 30) and a person's across projects (at most 60), the two counted together; 2-day TTL. A workspace's under `WS#<ws>#PRODUCTURL#…` (a person's counted per workspace) |
| `PRODUCTFILE#USER#<sub>#<YYYY-MM-DD>` / `COUNT` | A person's reads of a PDF, Word or PowerPoint product source on the projects API's assist twin of a UTC day (an announced upload or a Retry, at most 60); 2-day TTL. A workspace's under `WS#<ws>#PRODUCTFILE#…` |

Metric rows are kept indefinitely (no `ttl`). The table keeps TTL enabled for its operational rows (logs,
circuit-breaker failures, import history, voting sessions). Settings and other durable configuration rows
omit TTL. See [Processing Pipeline](processing-pipeline.md#rebuilding-aggregates-for-a-window) before
repairing counters.

### Projects table

A project uses `pk=PROJECT#<project_id>` (`WS#<ws>#PROJECT#<project_id>` for a workspace's project). Its sort keys
include `META`, `PERSONA#<id>`, managed artifact prefixes such as `PRD#`, `PRFAQ#`, and `PROTOTYPE#`, and
uploaded `DOC#` rows. The index `gsi1-by-type` lists items of one type, such as every project. A workspace's
project is also listed in its registry (`WS#<ws>#PROJECT_IDS` / `<id>`) and claims its id deployment-wide
(`PROJECT_ID#<id>` / `CLAIM`), in the same transaction as its `META` (`lambda/shared/ws_repo.py`).

`PRODUCT_CONTEXT` is the project's product description (12 fields), with `field_meta.<field> = {by, sub, at}`:
who last wrote each field (`person` for a person and the assistant's approval card, which runs
with the person's own token, `assistant` for an MCP client, an agent or a plan step, `extract` for an accepted
extract). `PRODUCT_DOC#<doc>` is one product source of any kind (`source_kind`: `file`, the default of an older
row, `url` or `interview`), with its status (`pending`, `extracting`, `ready`, `failed`), who added it
(`created_by`), its reading (`extracted_chars`, `truncated`, `method`, `pages`, `injection_flag`), a twin read's
claim (`extract_token`, `claimed_at`), an upload's declared `sha256`, a link's `url`, `final_url`, `title` and
`fetched_at`, and an interview's `interview_mode`, `session_id` and `proposal_id`. A project holds at most 20
sources, links and answers included, and at most 10 links: a working-set limit checked as each add is written (the
`META`'s `product_sources_rev`, moved by every add in the same transaction as its row and conditional on the version
the check read, so two adds at once cannot both take the last place; a voice interview the project filled up during
is saved past it and moves the version too); an
extract's cost is bounded by what it sends and by the counters above, not by the count of rows.

`PRODUCT_PROPOSAL#<YYYYMMDDTHHMMSSffffffZ>#<hex>` (`proposal_id` `pp_<stamp>_<hex>`, the newest sorts last) is one extract's proposal: its `status` (`open`, `partly_applied`, `applied`, `dismissed`, `superseded`),
`job_id`, `created_by`, `model` (the model that answered, the one asked for, the effort and the usage),
`prompt_version`, its `sources` (`S1`…: `doc_id`, name, kind, characters sent, `cut`) and `skipped_sources`, its
`fields` (each of the 12: `status`, `value`, `citations`, `confidence`, `note`, `seen`, `accepted`) and its
`questions` (one a field at most). A source's delete takes its citations out of every proposal; the values, notes
and the source's name stay, the source marked deleted. `PRODUCT_EXTRACT` is the project's extract lock (`lock_id`,
`started_at`, `started_epoch`, `started_by`, `job_id`, `released_at`), held by one extract at a time and taken over
16 minutes after it started; released by an update, never deleted, and neither exported nor bundled. An accept
also writes an `AUDIT#product_context` row (ids only: the project, the proposal, the fields, the actor and the
model), in the accept's own transaction; a workspace's accept writes it
to `WS#<ws>#AUDIT#product_context`, naming the workspace (`workspace`), kept when the workspace is deleted. No role
may change or remove a row of either partition (the audit-row guard denies `AUDIT#*` and `WS#<one id>#AUDIT#*`).

PRDs, PR/FAQs, and prototypes have internal version state in a separate partition
(`WS#<ws>#DOCUMENT_VERSIONS#PROJECT#<project_id>` for a workspace's project; `lambda/shared/project_keys.py`):

```
pk = DOCUMENT_VERSIONS#PROJECT#<project_id>
sk = <DOCUMENT_TYPE>#<title-digest>                 # series counter
sk = ALLOCATION#<DOCUMENT_TYPE>#<allocation-digest> # durable allocation history
sk = LEGACY_ASSIGNMENT#<counter sk>#<digest>        # a series' legacy assignments
sk = REVISION#<document id>#<revision:06d>          # an unmanaged document's saved revisions
```

These rows preserve monotonic version numbers and retry identity. They deliberately survive document
deletion; deleting or rewriting them can make delayed retries conflict or reuse version numbers. Manage
artifacts through the application/API, not by deleting internal rows directly.

### Jobs, conversations, and idempotency

- Job rows use TTL (`ttl`). Completed and failed jobs remain available briefly for progress and diagnostics;
  assist jobs expire after 1 day. The index `gsi1-by-status` lists jobs by status.
- Conversations are partitioned by authenticated user. Although the table has a `ttl` attribute configured,
  current conversation writes omit it, so rows persist until explicitly deleted or the stack is destroyed.
- Two writers share an assistant conversation item: the SPA (`POST /chat/conversations/{id}`) and the stream
  Lambda, which saves the conversation while a run streams (user turn + in-progress answer, `run_id`,
  `run_status` running/finished/failed/interrupted/stopped, `revision`). A reload mid-answer therefore finds
  the partial answer and the SPA polls until it finishes. The server owns a run's answer: an SPA save is
  refused (409) while the run is live (last write < 960 s ago) or when its `baseRevision` is older than the
  stored `revision`. The stream Lambda's role holds only `GetItem`/`PutItem` on the table; it writes only the
  verified caller's own partition (and, inside a workspace, the caller's `WS#<ws>#CONVERSANTS` row). Stop in the
  assistant writes a separate marker item in the caller's partition, `sk RUNCANCEL#{conversation id}`
  (`run_id`, `ttl` one day) through `POST /chat/conversations/{id}/cancel`;
  the running stream Lambda polls it (GetItem every 1.5 s), stops generating and saves the partial answer as
  `stopped`. The conversation list reads `CONV#` keys only, so the marker never lists. A platform admin who entered a
  workspace they are not a member of (their run there saves nothing) gets the marker in their own partition outside
  any workspace, `USER#{sub}` / `RUNCANCEL#{ws}#{conversation id}`.
- Idempotency rows use the `expiration` TTL attribute. Processor and aggregator keys share the table but use
  distinct namespaces.

## Data Explorer

The Data Explorer browses the raw-data bucket and edits selected S3 or feedback records. It is an
operational/debugging surface, not a replacement for project and version APIs. It is **admin-only** on every
route (raw S3 cannot be filtered by category access), and it cannot delete: there is no DELETE route at API
Gateway and its role holds no delete permission.

**In a workspace** ([multi-workspace.md](multi-workspace.md)): every route resolves `X-Workspace-Id`
first (400 for an empty header, the one 404 for a workspace the caller is not in) and is the workspace's admins' (a
member admin or an entered platform admin; an editor or a viewer 403, the deployment's `admins` group grants nothing
there; the web app waits for the role the server applies there, then shows a "for this workspace's admins" notice
to anyone else and sends nothing). It works on the workspace's own
objects, `ws/{ws}/…` of the raw bucket (shared/ws_repo.py `s3_prefix`, built from the resolved workspace only), and
every prefix and key on the wire is relative to that root (`raw/…`, `silver/…`, `exports/…`), so the browser reads
the same on both paths. A write in a workspace goes under `raw/` only (append-only, as the deployment's `raw/`; any
other prefix is a 400), checked against the workspace's own source profiles (on both paths for the key's source,
`raw/<source>/…`, and the content's `source_platform` when it differs: the stricter refuses); a write that asks for a reprocess is
queued for the workspace (its `workspace_id`, its source policy, its `s3_raw_uri` under `ws/{ws}/raw/`). A record
edit finds and updates the workspace's own item, with its categories and PII profile, keeps the record as it was
under `ws/{ws}/silver/` and bumps the workspace's data version. Without the header the routes are the deployment's,
but never a workspace's: the root lists no `ws/` folder, a prefix or key that is not plain names (an
empty, `.` or `..` segment, a control character) is a 400 on both paths, and then any whose first segment is `ws` is
one fixed 400. The role's S3 grant stays bucket-wide (IAM's `*` matches `/`), so the isolation is the handler's: the
root comes from the resolved workspace only, never from a header, body or key the caller sent.

Folders read by name, the stored key staying the row's tooltip: the top folders and source folders by their
label, and an avatar folder (`avatars/<persona id>`) by the persona and when it was made, "Persona 2 · Oct
24, 2026, 12:34 PM" (`persona_<stamp>_<hex>_<index>`), or "Persona · Oct 24, 2026, 12:34 PM" for an id
without a batch index (an imported persona, or an id from before the random suffix).

### API endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/data-explorer/buckets` | List available logical buckets |
| GET | `/data-explorer/s3` | List S3 objects |
| GET | `/data-explorer/s3/preview` | Preview file content |
| PUT | `/data-explorer/s3` | Create a file, optionally reprocess it (409 when overwriting an existing `raw/` key; 400 under `prototypes/`, `silver/` or `engineering/`, which are read-only here) |
| PUT | `/data-explorer/feedback` | Update a feedback record in place: only the fields that differ from the stored record; each is validated (enums, bounds) and put through the source's PII policy (the stricter of the item's and the profile's; `summary_only` refuses setting `original_text` / `normalized_text`, 400; `normalized_text` may be removed, `original_text` never (every review needs one); unreadable profiles 503). The write is conditional on the record being unchanged since it was read (its `updated_at`): 409 when a change landed meanwhile, 404 when it is gone. Before the update is tried, the record as it was is kept under `silver/` (a refused edit leaves that version, [Silver history](#silver-history-silver)), and the edit is stamped (`updated_by`, `change_reason: data_explorer_edit`) |

## S3 Import Bucket

The S3 import bucket (`voc-import-<account>-<region>`, `VocIngestionStack` output
`S3ImportBucketName`) is a staging bucket, separate from the raw data lake. A `.csv`, `.json` or
`.jsonl` file uploaded under `<source>/` triggers the `s3_import` ingestor, which queues each row for
processing under the source `S3 - <source>`. The bucket is versioned (an overwrite or delete is
recoverable for 7 days), staged files expire 90 days after upload, and `processed/` is reserved
(moved to Glacier after 30 days; a workspace's `ws/{ws}/processed/` copies move on the same day by the object tag
`voc-import-archived=true`, since a lifecycle prefix takes no wildcard: the migration's copy step puts it on each copy,
and a file an operator archives there by hand needs it too, e.g. `aws s3api put-object … --tagging voc-import-archived=true`;
a copy made before 8.00.00 has no tag and keeps its storage class until it expires). The import bucket is an inbox, not the archive: before a file is read,
its original goes to the raw lake (`raw/s3_import/…`, above) when the `s3_import` profile keeps whole
files. Reprocess works on staged files only: once a file has expired, `POST /s3-import/reprocess`
answers 404 naming the raw copy, and the file is uploaded again from it. Administrators use the file
explorer on the **S3 Bulk Import**
card in **Administration → Sources → Source settings**. Its API (`s3_import_handler.py`) is
**admin-only on every route**, because an upload ingests its rows into the pipeline and the listings
expose the bucket name and every staged file.

| Method | Endpoint | Who | Description |
|--------|----------|-----|-------------|
| GET | `/s3-import/sources` | Admin | List source folders (never `processed`) and the bucket name |
| POST | `/s3-import/sources` | Admin | Create a source folder (`[A-Za-z0-9_-]`) |
| GET | `/s3-import/files` | Admin | List `.csv` / `.json` / `.jsonl` files (`?source=`, `?include_processed=true`) |
| POST | `/s3-import/upload-url` | Admin | Presign a create-only PUT for `<source>/<file>`: 409 when the key holds a file, and the URL is signed with `If-None-Match: *` (S3 answers 412 to an overwrite). The PUT must send the returned `upload_headers`. To replace a file, delete it first |
| DELETE | `/s3-import/file/{key}` | Admin | Delete one staged file. 400 unless the key is exactly `<source>/<file.csv\|.json\|.jsonl>`: no leading `/`, no `..`, never `processed/` |
| POST | `/s3-import/reprocess` | Admin | Re-run one file through the `s3_import` ingestor, body `{key}` → **202** `{success, run}`. The key is `<source>/<file>` (validated as for delete) or `processed/<source>/<file>`; 400 for any other key, an empty file or one over the ingestor's 50 MB limit, 404 when the key holds nothing (the message says the staged copy expires and where the raw copy is) |
| GET | `/s3-import/reprocess/{run_id}` | Admin | One reprocess run `{run: {run_id, key, status: running\|completed\|error, items_found, started_at, completed_at, errors}}`; 404 when unknown |

`processed` and `ws` are reserved: neither is a source name (400 on create, upload, delete and reprocess), the
sources list never shows them, and `?source=` must be a source name (400 otherwise). A delete of a key that holds no
file answers 404 and writes nothing (the bucket is versioned, so deleting a missing key would add a delete marker);
the 404s never repeat the key they were sent.

**In a workspace** ([multi-workspace.md](multi-workspace.md)): a request with `X-Workspace-Id` is
resolved first (400 for an empty header, the one 404 for a workspace the caller is not in) and is the workspace's
admins' (a member admin or an entered platform admin; an editor or a viewer 403, the deployment's `admins` group
grants nothing there). Every route then acts on the workspace's own folder of the same bucket,
`ws/{ws}/<source>/<file>` (shared/ws_repo.py `s3_prefix`, built from the resolved workspace only), and every key in
a request or an answer is still `<source>/<file>`: the same explorer works on both paths (the
web app's explorer sends the workspace's header inside a workspace, shown there to the workspace's admins; a
platform admin's deployment view and the app outside any workspace send none). A request without the
header acts on the bucket's root folders and never lists under `ws/` or reaches a workspace's file (the
file listing reads the root's folders one by one and skips `ws/`, so a root folder named `ws` is hidden too). A
workspace's upload link is valid for 15 minutes, the deployment's for 2 hours (S3 checks the expiry when the upload
starts). A workspace's
reprocess run is `WS#{ws}#SOURCE_RUN#s3_import` / `<run id>` and its ingestor event names the workspace; another
place's run id is the unknown one's 404. An upload under `ws/{ws}/…` is ingested in that workspace: the trigger
reads the workspace from the key (only this API, for the workspace's admins, and the deployment's own operators
write there; the presigned PUT is for one exact key), a workspace that is not active is refused, and a key under
`ws/` whose id is malformed is refused unread. Its raw copy is under `ws/{ws}/raw/s3_import/…`, its import history
in `WS#{ws}#IMPORT_RUN`. The workspace's hard delete removes every version, delete marker and open upload under its
`ws/{ws}/` of this bucket (the `import_objects` sweep), and a file that lands there after that sweep (an upload begun
just before the delete) is handed to the delete by the trigger and removed too (8.00.00, docs/multi-workspace.md
"Export and delete", step 4). A workspace's staged files are not in its export: the export
holds the raw copy when the source keeps whole files, as the bucket is an inbox.

### Reprocessing a file

Ingested files stay where they were uploaded: the ingestor never moves or deletes them, so a file
listed in the explorer can be run through the pipeline again (the **Reprocess** action on each file
in the S3 Bulk Import explorer). Use it to recover rows after a partial
processing failure, or to restore rows after an accidental erasure.

- **Same code path as an upload.** The API async-invokes the ingestor with the S3 trigger's own event
  shape (one `ObjectCreated` record for the key) plus `execution_id` and `reprocess: true`.
- **Duplicates are skipped.** The processor derives a feedback id from the source and the row (the
  row's `id` column, else a hash of its text), not from the import time, and skips an id it already
  holds before any Bedrock or Comprehend call. Only rows missing from the data lake are imported again.
- **The source label must match.** That id includes the folder-derived source `S3 - <folder>`. A copy
  archived by hand as `processed/<folder>/<file>` is reprocessed as `S3 - <folder>`, like its original
  upload. An S3 upload event under `processed/` (a workspace's `ws/{ws}/processed/` too) imports nothing:
  only a reprocess of `processed/<folder>/<file>` reads an archived file again. So a file
  archived before it was ever imported (its import refused or failed) is read only by its reprocess, which
  needs it restored once the lifecycle rule has moved it to Glacier (30 days). A file moved to ANOTHER folder
  is a new source, and its rows are imported as new feedback.
- **Stored rows are not re-enriched.** To re-categorize feedback that is already stored, use
  *Reprocess existing feedback* in Administration → Taxonomy → Categories (`POST /settings/categories/reprocess`).
- **The run is a source run.** `POST /s3-import/reprocess` writes `SOURCE_RUN#s3_import` / `<run id>`
  (`running`) in the aggregates table, and the ingestor moves it to `completed` (with `items_found`,
  the rows sent to the processing queue, duplicates included) or `error` (the exception type only).
  `GET /sources/status?run_status=s3_import` and the assistant's `get_source_run` read the same rows.
  The S3 import API role may read and write only that partition and one workspace's
  `WS#{ws}#SOURCE_RUN#s3_import` (`dynamodb:LeadingKeys`, the workspace id pinned to one id's shape) and invoke
  only the `s3_import` ingestor. Without the plugin enabled, the route answers "not configured".
- **One live run per file (409).** A second `POST /s3-import/reprocess` for a file answers **409**
  ("This file is already being reprocessed") while a `running` run of that file started less than the
  ingestor's timeout ago (300 s, `infrastructure.ingestor.timeout` in `plugins/s3_import/manifest.json`;
  `INGESTOR_TIMEOUT_SECONDS` in `lambda/shared/s3_import_runs.py`). A finished run, or one still
  `running` but older than that (it timed out without closing its row), does not block. Two requests in
  the same instant can both start; that is harmless, because duplicates are skipped.
- **Only the import bucket is read.** The ingestor reads a record only when it names the bucket in its
  `S3_IMPORT_BUCKET` environment variable (set by `VocIngestionStack`, the bucket of the S3 trigger). A
  record for any other bucket is skipped with a warning, unread, because the API invokes the ingestor
  directly and the event's bucket is not trusted. A reprocess that reads no file this way ends `error`
  (`NoImportFileRead`), never `completed` with 0 rows. Its role's S3 grant is read/write on the import
  bucket only (and its KMS key).
- **Retries.** An upload's S3 event keeps Lambda's default 2 async retries, its only automatic recovery
  from a transient failure. A reprocess that fails is NOT retried: the ingestor closes the run `error`
  and returns instead of raising, so the row the explorer stopped polling never moves back to
  `running`. Press Reprocess again; the rows already queued are skipped as duplicates. A reprocess
  whose invocation crashes or times out (no `error` written) is still retried by Lambda under the same
  run id, and its `started_at` moves to the retry.
- **Raw archive.** A row is archived in a folder derived from its id and its date, under a key
  derived from its content, so a re-run of an unchanged file writes nothing new and a changed row is a
  new version next to the old one; a row with no date is archived under the day of the re-run.

## Data Flow

```
External source → Ingestor/API → S3 raw archive → SQS → Processor → Feedback table
                                                           │
                                                           └→ DynamoDB Stream → Aggregates
Projects UI/API → Jobs → Bedrock → Projects table + S3 artifact assets
```

## Write audit

Since 8.00.00 (TENETS.md D4) every accepted REST write (a POST, PUT, PATCH or DELETE that answered 2xx, by a
signed-in caller) of every API leaves one audit row, written by one middleware each handler installs
(`lambda/shared/write_audit.py`): the projects API (projects, documents, the Documents Library, review links, the
company personas, prioritization), the settings API, the engagement API (feedback boards and participants) and the
feedback forms API, and (G139) the chat, workspaces, users, agents, memory, Radar, integrations, scrapers, manual
import, S3 import, data explorer, feedback edit, logs and MCP tokens APIs. Two keep a record of their own by decision:
the ballots API writes a room vote's open and close row itself, its actor's kind alone
([prioritization](prioritization.md)), and the global MCP endpoint writes nothing of its own (each tool calls a domain
API as the token's minter, which records it). The job workers write no row of their own: a started job is named by its
`job_id` in the row of the route that started it (TENETS.md D6).

| Field | Holds |

| Field | Holds |
|-------|-------|
| `kind` | `write` |
| `operation` | the route as declared, `PUT /projects/<project_id>` |
| `target` | the route's ids by name, and a started job's `job_id`; a review link's id (a capability) and a user pool username (it can be an address) never |
| `actor` | `{sub, kind}`: a person, an admin, an agent, an MCP token or a plan step (with its `plan_id`); never an email |
| `version` | the app release that made the write (`APP_VERSION`) |
| `status`, `scope`, `at` | the answer's status; the workspace id, `deployment` or `unattributed`; when |

A workspace's write goes to its own `AUDIT#WS#{ws}` in voc-workspaces, which its export carries (the `audit` entity)
and its hard delete keeps; the deployment's to `AUDIT#write#{YYYY-MM-DD}` in the table of the API's rows
(voc-projects for the projects and MCP tokens APIs, voc-feature-requests or voc-participants for the engagement API,
voc-conversations for the chat API, voc-workspaces for the workspaces API's platform routes, voc-aggregates for every
other). No row holds a request's or an answer's content, and none expires. An erasure by email does not touch them: they name Cognito subs, never addresses. The
read POSTs (a project's chat context, the persona wizards' preview, the evidence pack, the library's context, a model
test, a memory retrieve, a workflow's validation, an import's column detection) and the public routes (the widget,
unsubscribe, the OAuth client's own calls) leave none. A row that cannot be written never fails its write:
it is logged and counted in the `WriteAuditFailures` metric (namespace `VoC`). `lambda/api/test/test_write_audit_contract.py`
fails for a new API handler or route argument outside the contract.

## Retention

Customer data is not deleted while the platform runs, apart from opt-in per-source retention and erasure
requests ([Source policies](source-policies.md)). Deleting the stacks keeps it by default (`protectData`);
under `-c protectData=false` it deletes all of it; back up first ([Deployment →
Teardown](deployment.md#teardown-with--c-protectdatafalse-back-up-first)). Details and the migration for
existing deployments: [Deployment → Data Retention](deployment.md#data-retention-nothing-is-ever-deleted).

- **S3 raw data:** kept under `raw/` while the platform runs, with every version, unless a source's
  retention or an erasure removes it (nothing there is overwritten or expires); the same holds for the
  Silver history under `silver/` and a workspace's `ws/<ws>/raw/` and `ws/<ws>/silver/`, and the quarantine
  (`quarantine/`, `ws/<ws>/quarantine/`, [above](#quarantine-quarantine-80000)). Only `scratch/`, voice
  scratch, workspace exports and the engineering caches expire ([above](#s3-raw-data-structure)); other
  prefixes keep their old versions. The bucket is deleted with the stack only under `-c protectData=false`.
  Project assets in the same bucket are managed by the project APIs.
- **Feedback:** no expiry unless a source profile sets `retention_days`; the table is deleted with the stack
  only under `-c protectData=false`.
- **Daily aggregate metrics:** no expiry; the table is deleted with the stack only under `-c protectData=false`.
- **Projects:** no expiry; the table is deleted with the stack only under `-c protectData=false`. With its TTL on
  (`enableProjectsTtl`: a new deployment's by default since 8.00.00, an existing one's with `-c enableProjectsTtl=true`,
  [deployment.md](deployment.md#enableprojectsttl)) the table expires the rows that carry a `ttl` (expired review links and their
  routing rows, reviewers' daily rate rows, verification fixtures), each removal recorded since 8.00.00 (an
  `AUDIT#delete` row of kind `ttl_expired`, ids only, by `voc-projects-ttl-audit` from the table's stream:
  [deployment.md](deployment.md#enableprojectsttl)); projects and their documents carry none.
- **Processing logs:** seven-day TTL.
- **Jobs and idempotency:** item-specific TTL appropriate to progress visibility or retry guarantees.
- **Conversations:** no automatic expiry on current writes; delete through the application/API when no
  longer needed.

## Querying Feedback

Use indexes rather than scans. For example, the deployment's items processed on one day come from
`gsi1-by-date` (a workspace's partition is `WS#<ws>#DATE#<day>`):

```python
response = table.query(
    IndexName='gsi1-by-date',
    KeyConditionExpression='gsi1pk = :pk',
    ExpressionAttributeValues={':pk': 'DATE#2026-01-08'},
)
```

Use the application APIs where possible: they enforce authorization, pagination ceilings, partial-window
reporting, and project tombstones that a direct table read bypasses.
