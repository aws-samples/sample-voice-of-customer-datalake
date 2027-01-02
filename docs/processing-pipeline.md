# Processing Pipeline

Every piece of feedback, whatever its source, passes through the same pipeline: it is archived to
S3, queued, validated, de-duplicated, enriched with Amazon Comprehend, Amazon Translate and Amazon
Bedrock, stored in DynamoDB and counted into the daily metrics. This document is for operators
and developers who need to understand, tune or repair that flow. Producers are described in
[Plugin Architecture](plugin-architecture.md); the tables and keys in
[Data Lake Structure](data-lake-structure.md).

## Overview

```
Plugin ingestors, webhooks,      ┌──────────────────────┐     ┌───────────────────────┐
manual / CSV / S3 import,   ───▶ │ voc-processing-queue │ ──▶ │ voc-feedback-processor│ ──▶ voc-feedback
feedback forms, email inbox      └──────────┬───────────┘     │ validate, de-dupe,    │        │
        │                                   │ 3 receives      │ Comprehend, Translate,│        │ DynamoDB stream
        ▼                                   ▼                 │ Bedrock               │        ▼
  raw/<source>/… (S3)              voc-processing-dlq         └───────────────────────┘  voc-aggregation-processor
                                                                                               │
                                                                                               ▼
                                                                                         voc-aggregates (METRIC#…)
```

Reviews of a Radar source (a message stamped with `radar_brand_key`, or, deployment-wide, a source
whose profile names a Radar brand) are stored in `voc-radar` instead of `voc-feedback` and never
reach the aggregates ([radar.md](radar.md)).

A message that carries `workspace_id` is processed in that workspace
([multi-workspace.md](multi-workspace.md)): its item, index partitions, log rows and idempotency
key are prefixed `WS#{ws}#`, its raw and Silver copies live under `ws/{ws}/`, and it is
classified with the workspace's own categories, dimensions and source profiles (the built-in
defaults when the workspace saved none, never the deployment's). A stamped Radar message goes to
the workspace's own Radar only when the brand is one of its own. A message without
`workspace_id` is stored deployment-wide.

## Step 1: Ingestion

Producers archive the raw item to S3 (`raw/<source>/…`, a workspace's under `ws/{ws}/raw/`), apply
the source's PII policy ([source-policies.md](source-policies.md)) and send a normalized message to
`voc-processing-queue`. A typical message:

```json
{
  "id": "source_unique_id",
  "source_platform": "webscraper",
  "source_channel": "review",
  "text": "The feedback content",
  "rating": 4.5,
  "created_at": "2026-01-08T10:30:00Z",
  "ingested_at": "2026-01-08T10:35:00Z",
  "brand_name": "Example Air",
  "url": "https://www.example-air.com/reviews/123",
  "s3_raw_uri": "s3://voc-raw-data-<account>-<region>/raw/webscraper/2026/01/08/abc123/<sha16>.json"
}
```

The queue and its DLQ are KMS-encrypted, refuse non-TLS access and take messages up to 1 MiB
(`lib/stacks/ingestion-processing-queue.ts`). The queue's visibility timeout is 6 times the
processor timeout plus the batching window (1,805 seconds). A message received 3 times without
success moves to `voc-processing-dlq`, which keeps it for 14 days.

## Step 2: Message validation

Every message is validated against `IngestMessage` in `lambda/shared/ingest_schemas.py`, which is
bundled with the processor. If the schema cannot be imported, the processor fails at cold start
instead of running unvalidated. Unknown fields are rejected, so every field a producer sends is
declared. `plugins/_shared/test/test_schemas.py::TestProducerShapes` pins one message per producer
(webscraper, app reviews iOS/Android, the Radar variants, s3_import, synthetic_reviews,
web_reviews, the GitHub webhook, manual-import confirm/CSV/JSON, feedback-form submit v1 and v2);
when you add a field to a producer, add it to that case.

| Field | Rule |
|-------|------|
| `id` | Required, non-blank, max 256 chars |
| `source_platform` | Required, non-blank display name, max 256 (for example `MyApp_iOS`, `S3 - surveys`, a scraper's name) |
| `text` | Required, max 50,000 chars; control characters removed, runs of 3+ newlines collapsed |
| `created_at` | Not more than 1 day in the future. A blank or unparseable value (s3_import's `""`, a scraped "3 days ago") falls back to `ingested_at`, else now |
| `rating` | Optional, 1-10 (the feedback widget's numeric scale is 1-10) |
| `url`, `source_url` | Optional, http/https, max 4,096 |
| `source_channel` | Optional, max 128 (`form_<form id>` for feedback forms) |
| `ingestion_method`, `source_origin`, `manual_import_job_id` | Optional manual-import provenance (64 / 256 / 256) |
| `preset_category`, `preset_subcategory` | Optional feedback-form routing, max 128 |
| `metadata` | At most 192 KB as JSON. Flat primitives (strings ≤ 1,000), plus `custom_fields` (≤ 20 scalar answers, keys ≤ 64) and a version 2 form's `form_answers` (≤ 30, texts ≤ 5,000) |
| `dimensions` | Optional, ≤ 10 entries, keys ≤ 32, values ≤ 64 ([dimensions.md](dimensions.md)) |
| `workspace_id` | Optional; a well-formed workspace id or the message is rejected, never stored deployment-wide instead |

The full field list is in [Plugin Architecture → The queue message contract](plugin-architecture.md#the-queue-message-contract).

### Validation failures

A message that fails validation is:

- logged to the aggregates table (`LOGS#validation#<source>`, a workspace's
  `WS#{ws}#LOGS#validation#<source>`, 7-day TTL) and counted in the `ValidationFailures` metric.
  The row holds the field paths and error types, never the record's content;
- failed as a batch item (`MessageRejectedError`), so SQS keeps it and, after 3 receives, moves it
  to the processing DLQ for inspection and re-drive. It is never deleted;
- listed under **Administration → System → Logs**.

A form's test response (`is_test` on the message or its metadata) is dropped before validation
and counted in `TestResponseDropped`.

The aggregator's DynamoDB stream source likewise retries a failing batch 3 times and then records
the discarded shard range on the `voc-aggregator-stream-failures` queue instead of dropping it;
`scripts/retention/replay_stream_failures.py` rebuilds the days those ranges touched
([Replaying discarded stream ranges](#replaying-discarded-stream-ranges)).

## Step 3: De-duplication

The processor derives a deterministic feedback id from the message
(`lambda/shared/feedback_keys.py`, `generate_deterministic_id` in the processor):

```python
# The source provides an id
feedback_id = sha256(f"{source_platform}:{source_id}")[:FEEDBACK_ID_LENGTH]   # 32

# Fallback for content without an id
text_hash = sha256(text[:500])[:16]
feedback_id = sha256(f"{source_platform}:{created_at}:{text_hash}:{url}")[:FEEDBACK_ID_LENGTH]
```

Before any Comprehend, Translate or Bedrock call, the processor checks whether that item is
already stored. A duplicate is skipped (`DuplicatesSkipped`). Two kinds of message update the
stored item in place instead: an item of a source whose manifest sets
`capabilities.updatesItems` (`github_issues`) whose content changed (`SourceUpdatesApplied`), and
a CSV dataset row the uploader confirmed as an update ([csv-import.md](csv-import.md)). Once an
in-place update lands, the item as it was before is kept under `silver/`.

A skipped duplicate that came in another upload file (a CSV / JSON upload, or a form import's
original, of the item's own scope) keeps that file on the stored item: one conditional
`UpdateItem` adds its URI to the item's `also_in_files` (`UploadFileLinked`), so an erasure of the
item lists the file for review ([source-policies.md](source-policies.md)). A CSV correction keeps
its earlier file there in the same update. The set holds at most 20 files (`MAX_SET_MEMBERS`).
Past that the file is not recorded and the item is marked `linked_files_more`
(`UploadFilesPastTheCap`, set once). An erasure of a marked item lists its scope's upload folders
(the CSV and JSON upload folders and the form imports' originals folder,
`retention.upload_folders`) for review besides the files it names, so the unrecorded file is still
covered. The cost is one conditional write per re-uploaded row on the source's partition, spread
across items; a write refused because the file is already linked changes nothing and emits no
stream record. The stream `MODIFY` a link emits costs the aggregator one claim write and no
counter write.

A CSV dataset upload's unchanged rows are never queued as records, but the file the upload
archived holds them too, so their items link it. The API queues one `csv_links` message per 100 of
their ids (`MAX_LINK_BATCH_IDS`, `lambda/shared/csv_links.py`: the source, the ids and the file's
URI, no key and no text), and the processor runs the same conditional link write per id, deriving
the key from the message's workspace, the source and the id (`_link_batch`). It creates nothing (an
item erased meanwhile stays gone), and a redelivered batch writes nothing twice. A write that fails
for any other reason fails the message after the batch's other ids, so SQS delivers the batch
again; a malformed batch goes to the DLQ. `voc-datalake/scripts/retention/redrive_csv_links.py`
replays link batches from the DLQ (a dry run unless `--apply --operator <id>`). Cost per re-upload
of an N-row file with no change: ceil(N / 100) messages (500 for 50,000 rows) and N conditional
`UpdateItem`s, spread across the items; the upload's answer and its import run count them
(`links_queued`).

## Step 4: Language processing

- **Language detection:** Amazon Comprehend detects the original language (`en` on failure).
- **Translation:** if it differs from the primary language (`-c primaryLanguage`, default `en`),
  Amazon Translate translates the text, stored as `normalized_text`.
- **Sentiment:** Comprehend provides a baseline label (positive, negative, neutral, mixed) and
  score (-1.0 to 1.0). The model's label and score replace it when the model returns them.

Comprehend and Translate receive at most 5,000 characters of text.

## Step 5: LLM enrichment

The processor asks Bedrock (the `enrichment` model surface, Claude Haiku 5.5 by default) for
structured fields. The prompts are `SYSTEM_PROMPT` and `USER_PROMPT_TEMPLATE` in
`lambda/shared/categorization.py`, shared with the category reprocess worker. The feedback text is
wrapped in `<reviews>` tags and the system prompt tells the model to treat it as data, never as
instructions. At most 3,000 characters of text go into the prompt. When the model call fails
(other than throttling), the item is stored with default values (`FeedbackProcessedWithoutLLM`).

### Extracted fields

| Field | Description |
|-------|-------------|
| `category` | Feedback category (from the configured list; an unknown answer becomes `other`) |
| `subcategory` | More specific classification |
| `journey_stage` | awareness, consideration, purchase, delivery, usage, support, retention, advocacy, unknown |
| `sentiment_label` | positive, neutral, negative, mixed |
| `sentiment_score` | -1.0 to 1.0 |
| `urgency` | low, medium, high |
| `impact_area` | product, operations, cx, tech, pricing, brand, legal, other |
| `problem_summary` | Brief description of the issue |
| `problem_root_cause_hypothesis` | Potential root cause |
| `direct_customer_quote` | Key quote from the feedback |
| `persona` | Inferred persona: name, type (existing_customer, prospect, churn_risk, advocate, unknown), segment, confidence; stored as `persona_name`, `persona_type`, `persona_attributes` |

When dimensions are configured, the same call also infers their values. A feedback form's
`preset_category` / `preset_subcategory` replace the model's category.

### Categories

Categories are read from the aggregates table (`SETTINGS#categories`, a workspace's
`WS#{ws}#SETTINGS#categories`) and cached for 5 minutes. Configure them in
**Administration → Taxonomy → Categories** (a workspace's in its Workspace settings), where each
category is also mapped to a product and its owners ([categories.md](categories.md)). Changes apply
to new feedback within the cache period. To re-categorize stored feedback, use **Reprocess existing
feedback** in the same editor ([Categories → Reprocess](categories.md#reprocessing-existing-feedback)).

Without a configuration the categories are:

```
delivery | customer_support | product_quality | pricing |
website | app | billing | returns | communication | other
```

### Changing the model

Model selection is configuration-driven; do not set `BEDROCK_MODEL_ID` on a Lambda. In
**Administration → AI models** (`/admin/ai`), an administrator chooses a curated Claude model
per surface (and an OpenAI GPT model for review pages read from the Bedrock web search index, a surface with
its own list: [deployment.md](deployment.md#review-pages-bedrock-web-search-openai-gpt-in-administration--ai-models)).
`lambda/shared/model_config.py` applies those choices to every caller.

For accounts that can invoke only one model, pin the deployment-wide default at deploy time:

```bash
npm run deploy:infra -- -c defaultModelId=global.anthropic.claude-sonnet-4-6
```

The id must be in the curated allowlist, the pin is write-once, and later per-surface admin choices
still take precedence. See [Pinning All AI Surfaces to One Model](deployment.md#pinning-all-ai-surfaces-to-one-model).

## Step 6: Storage

The enriched item is written to `voc-feedback` with a conditional put (`attribute_not_exists(pk)`),
so it never overwrites a stored item.

### Primary key

```
pk: SOURCE#{source_platform}      (a workspace's: WS#{ws}#SOURCE#{source_platform})
sk: FEEDBACK#{feedback_id}
```

Since 8.00.00 the key names the source alone (`lambda/shared/feedback_partitions.py` `item_key`); the brand is a label
(`brand_name`). An item stored before under `SOURCE#<brand>` stays readable there until the re-key copies it and marks
its scope ([Data lake structure → The feedback key](data-lake-structure.md#the-feedback-key-and-its-re-key-80000)).

### Index keys

```
gsi1pk: DATE#{processing date}      gsi1sk: {processing timestamp}#{feedback_id}
gsi2pk: CATEGORY#{category}         gsi2sk: {sentiment_score}#{processing timestamp}
gsi3pk: URGENCY#{urgency}           gsi3sk: {processing timestamp}
gsi4pk: FEEDBACK#{feedback_id}
gsi5pk: CHANNEL#{source_channel}    (sort key gsi1sk)
```

A workspace's item carries `WS#{ws}#` in front of every partition (`lambda/shared/feedback_partitions.py`).
The date index is keyed by when the item was processed, not by `created_at`. The indexes are
listed in [Data Lake Structure → Feedback table indexes](data-lake-structure.md#feedback-table-indexes).

## Error handling

### Bedrock throttling

`shared/converse.py` retries a throttled call with exponential backoff, up to 5 attempts. If
Bedrock is still throttling, the record fails (`BedrockThrottleRetry`), is logged to
`LOGS#processing#<source>` and returns to the queue; SQS retries it after the visibility timeout. On the record's
last delivery the review is stored pending instead (below), so an outage never sends new feedback to the DLQ.

### Reviews stored pending on a Bedrock outage (8.00.00)

An enrichment outage is Bedrock throttled after its retries (`ThrottlingException`), unavailable
(`ServiceUnavailableException`), a model not ready (`ModelNotReadyException`), a read timeout, or the model check
passing no model of enrichment's walk (`NoModelAvailable`): `lambda/shared/enrichment_outage.py`. Any other failed
model call is stored with the fallback values (`enrichment_mode: defaults`), as before.

- **Earlier deliveries** raise as before: SQS retries the record.
- **The last delivery** (`ApproximateReceiveCount` at the processing queue's dead-letter `maxReceiveCount`, 3, passed
  to the processor as `MAX_RECEIVE_COUNT`) stores the review through the normal write: the source policy applied,
  `enrichment: 'pending'`, and no category, subcategory, sentiment, urgency, persona or `gsi2` / `gsi3` keys
  (`FeedbackStoredUnenriched`). It counts in its day's total and its source only, never in a category, sentiment,
  persona, urgency or dimension counter, and the Feedback list, the detail page and the review modal show its
  category as "Not analysed yet". A `summary_only` source keeps no raw copy, so its stored text would be a
  placeholder: its record raises on the last delivery too, and the DLQ keeps the message for a redrive.
- **Its registry row**, put just before the review in voc-aggregates (`lambda/shared/enrichment_pending.py`):
  `ENRICH_PENDING` (a workspace's `WS#{ws}#ENRICH_PENDING`) / `FEEDBACK#{feedback_id}`, holding `item_pk`,
  `item_sk`, `feedback_id`, `source_platform`, `date`, `cause` and `pending_at`. No content, no `ttl`.

**The re-enrich pass** is the category reprocess worker's `pending` mode (`lambda/jobs/category_reprocess/pending.py`),
started every hour by its EventBridge schedule `voc-pending-enrichment-schedule` (`{mode: 'pending'}`). A scheduled rule
has no charge; each tick is one invocation and one Query per registry partition, and a model call only per pending
review (pay per use, TENETS.md tenet 7).

1. One pass at a time: a lease (`ENRICH_PENDING` / `LEASE`) the tick claims, each hand-over renews, the end deletes; a
   tick that finds it held does nothing, and a lease left by a stopped pass lapses after 20 minutes.
2. The deployment's partition, then each active workspace's, by workspace id (the `WORKSPACES` listing). A workspace
   that is not active is passed over: its hard delete sweeps its rows.
3. Each row's review, read strongly consistent in its own scope. Gone, or enriched meanwhile: its row is deleted.
   Pending: its input is the archived raw item when it links one, else its stored text (a `summary_only` review: the
   raw object only; without one it stays pending, counted `NoText`).
4. Enriched by the processor's path with the scope's categories and dimensions: the fields the outage left out, the
   `gsi2` / `gsi3` keys, the dimensions re-inferred (source, profile and manual values kept), the usefulness band and
   the provenance (`llm`); under `summary_only` the model's summary as its text. A failed model call that is no outage
   (an unreadable answer, a refused request) writes nothing: no fallback category is guessed, and the review and its
   row stay for the next tick (`PendingEnrichmentFailed`). A category a person set while it waited is kept. The review as it was is kept first (Silver history,
   reason `enrichment_retry`), then the in-place update, conditional on `enrichment = 'pending'`, which it removes,
   stamped `updated_by` `{sub: enrichment_retry, kind: job}` and `change_reason` `enrichment_retry`. The aggregator's
   MODIFY then counts the review in every family it skipped.
5. Its registry row is deleted (a DeleteItem held to the registry's partitions).

An outage again ends the pass where it is: every row is left, and the next tick tries again. A read or write error of
one row leaves that row and goes on; an unexpected one ends the invocation, every row left for the next tick. Before its time runs out the pass hands over to a new invocation of the worker from the row
after the last one done (at most 24 hand-overs; the next tick goes on). A category reprocess job leaves a pending
review as it is (counted `unchanged`): its enrichment is the pass's.

**Where the rows go.** The pass deletes a row once its review is enriched or gone; voc-retention deletes a deleted
pending review's row after it (an erasure or a retention window, `lambda/jobs/retention/copies.py`); a workspace's
hard delete sweeps `WS#{ws}#ENRICH_PENDING` (family `enrichment_pending`). A workspace's export leaves the registry
out, listed in its manifest's `not_exported.enrichment_pending` as operational rows (the owner's decision): the
reviews themselves are exported with the feedback, each marked `enrichment: pending`. The migration into default
refuses while the deployment's partition holds a row (a blocker family): wait for the pass to empty it.

**How many wait.** Administration → System → Logs → Environment shows `pending_enrichment` (`GET
/logs/system/environment`): the total, the deployment's, and how many workspaces hold any (counts only, no workspace
named; `lambda/shared/enrichment_pending_counts.py`). The pass's metrics: `PendingEnrichmentEnriched`,
`PendingEnrichmentGone`, `PendingEnrichmentAlreadyEnriched`, `PendingEnrichmentNoText`, `PendingEnrichmentFailed`,
`PendingEnrichmentRefused`.

### Processing errors

Other errors are logged to the aggregates table (`LOGS#processing#<source>`, 7-day TTL: the error
class and a fixed message, never the record's content) and shown in
**Administration → System → Logs**. The record fails and SQS retries it.

## Idempotency

Both consumers de-duplicate against the `voc-idempotency` table, because their event sources
deliver at least once.

### Processor (SQS)

AWS Lambda Powertools idempotency:

- Idempotency key: `{source_platform}:{source_id}`, plus a content fingerprint for issue-tracker
  records and the content digest for a CSV correction; a workspace's key is prefixed `WS#{ws}#`, so
  one source item in two workspaces is processed in each
- Records kept for 1 hour
- Prevents duplicate writes on SQS retries
- The record holds the outcome (`{status, feedback_id}`), never the item: the write runs inside the
  idempotent function, so a redelivery within the hour writes nothing (`IdempotencyReplayed`). The
  table keeps no point-in-time recovery: a one-hour cache whose backups would keep erased data.
- An erased item is never written back (`shared/erased_items.py`). The processor reads the
  item's tombstone before the enrichment and again before the put. A message queued before the removal
  (its body's `ingested_at`, or the earlier of it and SQS's `SentTimestamp`), or with no `ingested_at`,
  is refused whatever removed the item; one queued after it only when a person's or an item's erasure
  request removed it, never after a whole-source erase or a retention window (`ErasedItemRefused`).
  A refusal is never stored as the record's outcome, and a re-import the rule lets through is processed
  again even within the hour. Every producer of an item's message sets `ingested_at`
  (`shared/queued_stamp.py`).

Without `IDEMPOTENCY_TABLE` the processor logs a warning and runs without this protection.

### Aggregator (DynamoDB Streams)

A stream record whose `pk` is `WS#{ws}#…` is counted into that workspace's own rows
(`WS#{ws}#METRIC#…`); every other record into the deployment's. A record whose key starts `WS#`
but names no workspace is left out of every counter (`AggregatorWorkspaceRecordsSkipped`).

The aggregator applies one counter update per dimension (`counter_dimensions` in
`voc-datalake/lambda/shared/counter_dimensions.py`, which the counters' rebuild reads too; the number varies with the item and the list is
designed to be extended) plus a running average per feedback record. Two families count per source (8.00.00):
`METRIC#daily_source_category_sentiment#{source}#{cat}#{label}`, each category and sentiment pair (the Radar
comparison's "us" side, and a threshold trigger over `scope.sources` per category), and
`METRIC#daily_source_subcategory#{source}#{cat}#{sub}`, one row per review with a key-safe subcategory and no sentiment
split (a threshold trigger over `scope.sources` per subcategory, the owner's decision of 2026-12-27). Like every
counter they move when an edit changes the item's source, category or subcategory, and a removal takes them back down;
a day before 8.00.00 has none until a [rebuild](#rebuilding-aggregates-for-a-window). Its event source is
configured with `retryAttempts: 3` and `reportBatchItemFailures: true`, so a batch that partially
fails re-presents records whose writes already landed. Because these counters are only ever
incremented, that divergence would be permanent.

An **arrival** (`INSERT`) therefore claims the stream record's `eventID` in the idempotency table
inside the *same* `TransactWriteItems` as its counters:

- Idempotency key: `aggregator#stream#{eventID}` (namespaced, since the table is shared with the
  processor)
- Claims expire after 48 hours, longer than the 24 hours a stream record can survive
- A redelivered record cancels the transaction and changes nothing
- A record that fails partway leaves *nothing* applied, so the daily total cannot disagree with
  the sum of the per-category counts

A **reversal** (`REMOVE`, and the decrement half of a `MODIFY`) is *not* transacted, by design.
Every decrement is a conditional write (`attribute_exists(pk) AND #field >= :floor`) whose refusal
the code reads to decide what to do next, while `TransactWriteItems` reports no per-item outcome:
one refused item cancels the whole transaction. A reversal is claimed all the same, by a claim
that is not a transaction participant (`shared/stream_claims.py`):

- Before its writes, the reversal puts `aggregator#reversal#{eventID}` in the idempotency table
  (conditional, 48-hour expiry). Refused = an earlier delivery reversed this record, and the
  redelivery writes nothing.
- When the writes fail, the claim is released (`claim_state: released`), so the stream's retry runs
  the record again.
- A run of `REMOVE`s claims each record before the joint writes and releases the ones that failed.
- Residuals, in the "a missed `-1` beats a second `-1`" direction: a function that dies between its
  claim and its writes (a timeout) leaves the claim, and the retry skips that reversal; a claim that
  cannot be written at all fails open (the reversal runs unclaimed, bounded by the floor); and a
  reversal whose writes fail part-way (a throttle after some counters moved) is released, so the
  retry moves the counters that had landed a second time, bounded by the floor.
- An average reversal subtracts the score the item carries NOW, which can differ from the one its
  arrival added (an edit whose two halves were split across batches, a replayed record), so the
  day's `sum` can drift from its `count` (`count` is floored, `sum` cannot be).
- Both stay by design (8.00.00). The claim cannot join the conditional writes' transaction, and no
  per-item record of the applied score is stored: every deleter (`voc-retention`, a workspace's
  delete) would have to know that row, and it would halve the records one arrival transaction
  holds. The daily aggregates reconciliation detects the drift, and
  `voc-datalake/scripts/retention/rebuild_aggregates.py` ([below](#rebuilding-aggregates-for-a-window))
  repairs it with absolute values.

`AggregateRecordReplayed` in CloudWatch counts the arrivals and the reversals a claim refused.

A **run of consecutive `REMOVE` records** in one batch (a bulk delete) is reversed together: one
conditional `update_item` per distinct counter (`-n` under `#field >= n`) and one per day for the
average, instead of one per record. The result is the same as one at a time: the combined write is
kept only when its outcome is every record's (the row held all `n`, or there is no row at all); a
row below `n`, or a failed request, falls back to one `-1` per record in record order. An `INSERT`
or `MODIFY`, or a record of another scope, ends the run, and each record still succeeds or fails on
its own (`_RunCoalescingProcessor`; pinned against moto by `aggregator/test/test_removal_run.py`).

A **run of consecutive `INSERT` records** (a bulk import) is applied in joint transactions. Each
carries every record's dedupe claim plus ONE increment per distinct counter, summed over the
records (`+n`), and one average increment per day (the scores summed in DynamoDB's own decimal
context, `count + n`), packed so a transaction stays within DynamoDB's 100 items. Exactly-once is
unchanged, because each record's claim commits in the same transaction as the sums that include
it. When a cancellation names refused claims (records an earlier delivery applied), those records
are reported "already applied" and the rest is re-sent; contention backs off as the one-record path
does; anything else (a validation error, contention past `TRANSACT_WRITE_ATTEMPTS`, a sum that
would round) applies the group's records one at a time through the one-record path, so a poison
record still fails alone. A record with no `eventID` or a non-numeric score goes through the
one-record path up front. Records are joined only when `IDEMPOTENCY_TABLE` is set
(`aggregator/test/test_arrival_run.py`).

#### What a transaction costs, and where contention shows up

- **An arrival costs a little over twice the write capacity, billed on two tables.** DynamoDB
  charges a transactional write at 2× the WCU of the same write sent on its own, and the
  transaction adds the dedupe claim, which lands in the idempotency table. On the aggregates table
  an arrival costs `(counter_dimensions + 1) × 2` WCU (one write per dimension plus the average); on
  the idempotency table, `1 × 2`. The total is `(counter_dimensions + 2) × 2` WCU. Both tables are
  on-demand, so this is cost, not a capacity limit.
- **Same-date records contend.** Every record of a date moves `METRIC#daily_total`, and
  `TransactWriteItems` conflicts on a contended item where two plain `update_item`s would have
  serialized. A bulk import (the `s3_import` plugin, or `TRIM_HORIZON` after a redeploy) produces
  this at volume. The same shape produces throttling, which for a transaction arrives as a
  cancellation carrying a `ThrottlingError` reason, so botocore's own retry policies never match it.

Contention converges rather than losing records, and it is bounded in three places. The
transaction is re-attempted in process with a jittered backoff when the cancellation is transient
(contention or throttling, the reasons in `_RETRYABLE_CANCELLATION_REASONS`, never a validation
failure), up to `TRANSACT_WRITE_ATTEMPTS = 3`, with waits of 25-50 ms and then 50-100 ms. Past that
bound the stream redelivers the record. The claim makes every one of those retries a no-op if an
earlier attempt landed.

`AggregateTransactionConflicted` in CloudWatch is the number to watch, since a retry that succeeds
is otherwise invisible.

**Why bulk imports conflict.** An import writes many feedback partitions, so the stream has many
shards and Lambda runs one invocation per shard at once. Every record of the import day touches the
same rows (`METRIC#daily_total`, the day's sentiment average, its sentiment and category
counters), and two transactions on one item at the same moment cancel with `TransactionConflict`.
The joint arrival transactions above reduce this: on a batch of 100 same-day arrivals, 100
transactions become 2, 1,139 aggregate-row writes become 100, and the transactions touching
`METRIC#daily_total` go from 100 to 2 (`test_arrival_run.py` pins the numbers). If the metric still
climbs during an import, the levers are the event source's `batchSize` (currently 100; larger
batches join more records per transaction), `maxBatchingWindow` (30 seconds) and
`parallelizationFactor` (keep the default 1: a higher value runs more concurrent invocations per
shard on the same rows) in `voc-datalake/lib/stacks/processing-stack-consolidated.ts`. Do not widen
the transaction: that would put the conditional reversal writes inside it and remove the protections
described above.

## Rebuilding aggregates for a window

Aggregate rows are pre-computed counters, so drift already stored stays stored. The idempotency
above stops new drift but repairs nothing written earlier. The daily aggregates reconciliation
(below) finds drift and names its repair; the procedure below is the repair, run by an operator
with the script or, for one scope and date range, by an admin from Administration
([Rebuilding aggregates from Administration](#rebuilding-aggregates-from-administration)).

**Write absolute values. Never replay deltas.** The counter updates use
`SET #field = if_not_exists(#field, :zero) + :inc`, so a delta replayed against a missing row (a
legacy row that aged out under the old 90-day TTL, or one never written) *recreates* that row with a
negative count, which `/metrics/summary` would then serve as that day's figures. An absolute `PUT`
cannot do that: it either overwrites a row that is there or writes the correct value for a row that
is not.

For each date `D` in the window:

1. **Recompute from source.** Query the feedback table for the items of `D` and count them per
   dimension: total, `source_platform`, `category`, `sentiment_label`, `persona_type` bucket,
   `urgency == 'high'`, the category+sentiment pair, the per-source category+sentiment and subcategory
   rows (8.00.00) and the other entries of `counter_dimensions`
   in `voc-datalake/lambda/aggregator/handler.py`. Read the dimensions and their pk spellings from
   there rather than re-deriving them: a rebuild that buckets differently from the writer produces
   rows the read path cannot find.
2. **Write each row with `put_item`**, not `update_item`: `{pk, sk: D, count: <the recomputed
   number>, updated_at: <now>}`, with no `ttl` (metric rows are kept indefinitely), plus
   `metric_type` for the source and persona partitions (the `metric_type` index is how
   `/metrics/sources` and `/metrics/personas` find them). For the average row, write `sum` and
   `count` from the scored items of `D`.
3. **Any date with feedback can be rebuilt.** Metric rows do not expire, so there is no retention
   window to stay inside. On a deployment migrated from the old 90-day TTL, rebuilding older dates
   restores their missing rows.
4. **Zero the rows the rebuild did not write** for a date it did rebuild: `put_item` them with
   `count: 0` rather than deleting them. A bucket that has dropped to zero items still has a row
   holding its old count, and writing only the buckets that now have items leaves that stale row.
5. **Zero a persona row of the old axis on every date** (8.00.00). A `METRIC#persona#…` row whose
   bucket is not an archetype (`PERSONA_ARCHETYPES`, `voc-datalake/lambda/shared/feedback.py`) was
   written by the pre-6.x `persona_name` derivation (free-text names and `Unknown`). No item
   produces one now and no reversal brings one down, so the rebuild zeroes it on every date of its
   window, a date with no feedback left included. Run it once with no window after upgrading a
   deployment that has such rows (`/metrics/personas` answers `has_legacy_persona_buckets: true`;
   a zeroed row no longer sets it).

If the window is wide, do this against a copy of the table first: steps 2, 4 and 5 overwrite counters
by design, and they are the only steps that do.

`voc-datalake/scripts/retention/rebuild_aggregates.py` implements this procedure (same CLI as
`remove_ttl.py`: `--stack`/`--region` or explicit table names, `--from`/`--to` to limit the window).
It is a dry run unless `--apply` is passed, and prints a per-dimension summary, including whether
the sum of the daily totals equals the dated items. It also lowers the earliest-data watermark
(`METRIC#meta` / `earliest_date`) to the oldest rebuilt date, and (8.00.00), when the window runs to the newest data
(no `--to`), the day the per-source category and subcategory counters are whole from (`METRIC#meta` /
`source_counters_from`, one row for both families, which started together in 8.00.00;
`lambda/shared/source_counters_from.py`, which the aggregator first sets to the day after its first count since the
deploy) to the window's first day: a threshold trigger over `scope.sources` then stops reporting `counts_start`
([autonomous-agents.md](autonomous-agents.md#triggers-and-budgets)). Two guards make it safe beside the
live aggregator: `--apply` refuses while any item was processed within `--settle-hours` (default
24, the stream retention: such an item's INSERT may still be in flight and would be counted twice;
`--allow-recent` overrides once the aggregator's `IteratorAge` is zero), and every put is
conditional on the row being unchanged since the run started, so an aggregator write that lands
mid-run is reported, not overwritten (a re-run recomputes it). No dedupe claim is needed: the
aggregator's claim is per stream record and the rebuild consumes none. A re-run writes only rows
whose stored value differs, so it is idempotent and resumable.

One scope per run ([Multi-workspace](multi-workspace.md)): by default it rebuilds the deployment's
`METRIC#…` counters from the deployment's items only (a workspace's item is reported as "workspace
items (not counted)"); `--workspace ws_…` rebuilds that workspace's counters (`WS#{ws}#METRIC#…`,
`metric_type` `WS#{ws}#<type>`, its own watermark `WS#{ws}#METRIC#meta`) from that workspace's items
only, every row put through the workspace layer. An item whose key starts `WS#` but names no
workspace is counted in neither and reported. Rebuild each workspace that needs it with its own run.

## The daily aggregates reconciliation

`voc-aggregates-check` (VocProcessingStack, `lambda/jobs/aggregates_check/handler.py`, 8.00.00) runs at
04:20 UTC from an EventBridge rule: on by default, pay per use, no fixed cost. For the deployment and
every active workspace it recounts **yesterday** (UTC) from that day's stored items, with the same
bucketing as the rebuild (`lambda/shared/aggregate_rebuild.py`, which the script imports; both per-source families
included), and
compares the result with the stored counter rows. **It never rewrites a counter.**

- **Reads.** A scope's day partition of `gsi1-by-date` (`DATE#{day}`, `WS#{ws}#DATE#{day}`), never a
  Scan, and the counter rows of the recount's keys (BatchGetItem). Only `count` and, on the average
  row, `sum` are compared: the figures the metrics reads add up.
- **One result row per scope and day**, in the scope's own partition of voc-aggregates:
  `AGGREGATES_CHECK` / `{day}` or `WS#{ws}#AGGREGATES_CHECK` / `{day}`, kept 90 days (`ttl`), swept with
  a workspace's settings by its hard delete, never exported (operational). `status` is `match`,
  `mismatch`, `unsettled` (an item of the day was processed within the last hour: its stream record
  may not be counted yet, so no verdict) or `too_large` (more than 20,000 items that day: not read
  further, so the run stays bounded). A mismatch lists the first 25 counters that differ (the counter's
  key, the field, the stored and the expected number, never an item or its text) and the repair:
  rebuild that day from Administration, or `rebuild_aggregates.py --from D --to D [--workspace ws_…]
  --apply`, after [replaying discarded stream ranges](#replaying-discarded-stream-ranges) when
  `voc-aggregator-stream-failures` holds messages.
- **The metric.** Every invocation prints `AggregatesMismatch` (namespace `VoC`, by `Deployment` and
  `service` `voc-aggregates-check`, so two deployments in one account and Region never page each other), how many counters disagreed, 0 included. Its CloudWatch alarm
  (`aggregates-mismatch`, Sum above 0 in five minutes) exists only while alerting is on
  (Administration → System → Logs → Alerts, `lambda/shared/ops_alerts.py`), like every runtime alarm.
- **Bounded and resumable.** A scope whose row of the day is already there is skipped; before its time
  runs out the job invokes itself with the rest of the day (`{"mode": "continue", "day", "generation"}`),
  at most 20 times. An operator may invoke it with `{"day": "YYYY-MM-DD"}` for a past day.
- **The migration.** While M3's freeze is set, or once the deployment moved, the deployment's scope
  is left (`migration_quiet.py` names its schedule as skipping); each run is recorded first
  (`shared/scheduled_runs.py`).

What it cannot see: a counter of the day that the recount does not produce at all (a bucket whose
last item left that day) is not among the keys it reads. The rebuild zeroes such a row.

Least privilege (`lib/stacks/aggregates-check-worker.ts`, pinned by its test): the day Query on
voc-feedback, GetItem and BatchGetItem of the counter and result partitions, PutItem of its result
rows and its run row only, the workspaces' listing and the migration's freeze and mark, its own async
invoke and the Core key. No Scan, no update, no delete.

## Rebuilding aggregates from Administration

An admin rebuilds one scope's counters for a date range (at most 92 days, none after today) from
Administration → Taxonomy → Categories, or a workspace's admins from its Workspace settings, under
"Rebuild the counters" (`POST /settings/aggregates/rebuild {date_from, date_to}`, 202; `GET` answers the
newest rebuild and the newest daily check, `lambda/shared/aggregates_rebuild_routes.py`). The worker,
`voc-aggregates-rebuild` (`lambda/jobs/aggregates_check/rebuild.py`), runs the procedure above for
each day of the range: the day's items from its gsi1 partition, the recount, a zero for every stored
row the recount did not produce, absolute puts conditional on the row being unchanged since the job
started, the earliest-date watermark lowered, the scope's data version bumped. It never deletes.

- **One replay of a scope at a time.** The rebuild's jobs (`ab_…`) live in the scope's category
  reprocess partition and take its lock (`shared/reprocess_jobs.py` `claim_lock_for`): a rebuild never
  recounts counters a reprocess is still moving, and either start is a 409 while the other runs.
- **Recorded.** The job row names who started it and when, the range and the progress (`days_done`,
  `rows_written`, `rows_unchanged`, `rows_zeroed`, `rows_conflicted`), and its end is a job notice
  (`aggregates_rebuild`).
- **Days it leaves.** A day with no item (`days_empty`, as the script leaves it), with more than
  20,000 items (`days_too_large`: use the script) or with an item processed within the last hour
  (`days_unsettled`: a put now would count it twice once its stream record lands; run it again later).
  The script's guard is 24 hours, the stream's retention; the app's hour assumes the aggregator keeps
  up (its `IteratorAge` alarm says when it does not).
- **Per workspace.** A workspace's job reads its own day partitions and its own counters (its rows on
  `gsi2-by-workspace-counter`, then by key) through the workspace layer, and stops, cancelled, once
  the workspace is being deleted. The deployment's job finds its stored counters the same way, on the
  index's `COUNTERS` partition (8.00.00: the worker has no Scan of voc-aggregates; the operator script
  still scans with the operator's credentials).
- **After an upgrade to 8.00.00.** Deployment counters written before 8.00.00 carry no `ws_counter`, so
  voc-retention stamps them first, on its own (the layout backfill's `deployment_counters` step, started by
  the daily retention window; its mark `PLAN#registry_backfill` / `DEPLOYMENT_COUNTERS` in voc-agents is
  written by a second pass at least 12 hours after the first). Until the mark is there a deployment job
  ends `failed` with "The deployment's counters are still being listed for the rebuild": nothing is read
  or written, and no row is left unzeroed silently. Start it again a day or two after the upgrade. A
  deployment created on 8.00.00 or later needs no wait (its plans mark says `born`). A workspace's job is
  not affected.
- **After a cancelled workspace delete** (8.00.00). While a workspace is `deleting` the aggregator skips
  its stream records, and records each one's day on the workspace's stale days (`WSDELETE` /
  `{ws}#STALE` in voc-workspaces, day strings only; `lambda/shared/stale_counter_days.py`). A cancel marks
  the delete's job row `counters_rebuild` `pending`. Once a day at 05:10 UTC (an EventBridge rule, pay per
  use) the same worker (`{"mode": "after_cancel"}`, `lambda/jobs/aggregates_check/after_cancel.py`)
  starts one rebuild job of that workspace for the stale days that have ended (none of today's, so every
  record of them has settled), at most 92 days, reads its outcome the next day, takes the recounted days
  out and ends `completed`, the job's id and outcome on the row (`job_id`, `last_job_id`, `rebuilt_days`).
  It waits while the workspace is deleting again or another replay holds its lock; a job that did not
  recount every day is tried again, three times, then the rebuild ends `failed` with what to do
  (`WorkspaceCountersRebuildFailed`). A delete cancelled before 8.00.00 (its marker a string) gets the
  days of its fence and its cancel. No operator step.

Least privilege (`lib/stacks/aggregates-check-worker.ts`): the day Query, the Scan, the workspace
counters index Query, GetItem and BatchGetItem of the counters, PutItem only on `METRIC#*` and
`WS#{one id}#METRIC#*`, UpdateItem only on the job partitions and the scope's `METRIC#meta`, a
workspace's status, its own async invoke, the Core key and the `jobs` publish; for the run after a
cancelled delete, a projected Query of `WSDELETE`, a projected GetItem of the stale days, an UpdateItem
there of `counters_rebuild` and `stale_days` alone, and GetItem and PutItem of a workspace's job rows.
No delete.

## Replaying discarded stream ranges

When a batch still fails after its 3 retries, the aggregator's stream source puts a pointer to it on
`voc-aggregator-stream-failures` (its shard id and first and last sequence numbers, never the records), and the
counters of those records were never applied. `voc-datalake/scripts/retention/replay_stream_failures.py` (8.00.00)
repairs them with the rebuild above, never by replaying a delta:

```bash
python scripts/retention/replay_stream_failures.py                          # dry run: the days and scopes it would rebuild
python scripts/retention/replay_stream_failures.py --apply --delete-replayed
```

- It reads every message without consuming it (each is hidden for the run and made visible again at its end).
- A range the stream still holds (records live 24 hours) is read back from the stream, from its first sequence
  number to its last: each record's old and new image name the day and the scope (the deployment's, or the workspace
  of a `WS#…` key) to rebuild.
- A range the stream has already trimmed cannot be read. Its days are derived from when its batch arrived, for the
  deployment and each `--workspace ws_…` given, and the summary says so: an edit or a removal in it of an item dated
  earlier is not found that way, so run `rebuild_aggregates.py` with no window as well. Its message is never deleted.
- Each scope is rebuilt over one window, its first day to its last, with the rebuild's own guards (`--settle-hours`,
  `--allow-recent`, conditional puts). `--delete-replayed` (with `--apply`) deletes the messages of the ranges read
  back from the stream once every rebuild applied cleanly.

The queue is found by its name (`voc-aggregator-stream-failures…`; `--queue-url` when there are several). The
operator's role needs `sqs:ReceiveMessage`, `ChangeMessageVisibility` and `DeleteMessage` on the queue (and
`kms:Decrypt` on its key), `dynamodb:GetShardIterator` and `GetRecords` on the feedback table's stream, and the
rebuild's own reads and puts.

## Monitoring

### Metrics

Processor metrics (CloudWatch namespace `VoC`):

| Metric | Description |
|--------|-------------|
| `FeedbackProcessed` | Items processed and stored |
| `FeedbackProcessedWithLLM` | Items with successful LLM enrichment |
| `FeedbackProcessedWithoutLLM` | Items stored without LLM fields because enrichment failed |
| `ValidationFailures` | Messages that failed validation |
| `DuplicatesSkipped` | Duplicate items skipped |
| `IdempotencySkipped` | Records skipped because the same record was already in progress |
| `IdempotencyReplayed` | Redelivered records answered from the idempotency store, nothing written |
| `BedrockThrottleRetry` | Records returned to the queue after Bedrock throttling |
| `FeedbackStoredUnenriched` | Reviews stored pending on an enrichment outage's last delivery (8.00.00) |
| `RadarPendingRefused` | Radar reviews refused (retried, then dead-lettered) because they still owe their PII check or enrichment: Radar never stores one pending (8.00.00, [radar.md](radar.md)) |
| `SourceUpdatesApplied` | Stored issue-tracker items refreshed in place |
| `CsvUpdatesApplied`, `CsvUpdatesReenriched`, `CsvUpdatesFieldsOnly` | Confirmed CSV corrections applied (fields only when the re-enrichment failed) |
| `UploadFileLinked`, `UploadFilesPastTheCap` | Upload files linked to a stored item, and links past the 20-file cap |
| `ErasedItemRefused` | Messages not written because their item was erased |
| `TestResponseDropped` | Form test responses dropped before processing |
| `RadarFeedbackProcessed` | Radar reviews stored in `voc-radar` |
| `WorkspaceMessagesDropped` | Messages of a workspace that is not active (being deleted), acked without being stored |
| `WorkspaceMessagesRefused` | Messages whose `workspace_id` is not a workspace id, rejected to the DLQ |

Aggregator metrics (one per behaviour, so a reversal is not hidden behind an insert):

| Metric | Description |
|--------|-------------|
| `AggregatesUpdated` | Arrivals applied |
| `AggregatesReversed` | Deletions reversed out |
| `AggregatesRebucketed` | Edits that moved a counter |
| `AggregateWriteRefused` | Conditional writes DynamoDB refused (nothing to correct) |
| `AggregateWriteDeclined` | Writes the handler chose not to attempt |
| `AggregateRecordReplayed` | Redelivered stream records the dedupe claim refused |
| `AggregateTransactionConflicted` | Transactions re-attempted after contention or throttling on a shared row |
| `AggregatorInactiveWorkspaceRecordsSkipped` | Records of a workspace that is not active (being deleted), left out of every counter |
| `AggregatorWorkspaceRecordsSkipped` | Records whose key starts `WS#` but names no workspace, left out of every counter |

### Logs and alarms

- CloudWatch Logs: `/aws/lambda/voc-feedback-processor-<account>-<region>` and
  `/aws/lambda/voc-aggregation-processor-<account>-<region>`.
- **Administration → System → Logs**: validation and processing errors, and **System errors**
  (this deployment's Lambda errors, workflow failures and API 5xx from CloudWatch, grouped by
  source; [deployment.md](deployment.md)).
- **Administration → System → Logs → Alerts** creates CloudWatch alarms on the processor and
  aggregator errors, the aggregator falling more than 15 minutes behind its stream (`IteratorAge`),
  the processing DLQ and the stream-failure queue (`lambda/shared/ops_alerts.py`). None exists until
  an administrator turns alerting on.

## Performance

The processor reads SQS messages in batches of up to 10, gathered for at most 5 seconds, with at
most 20 concurrent invocations. The records of a batch are enriched 5 at a time
(`ENRICHMENT_CONCURRENCY`), so a full batch takes about two records' worth of enrichment rather than
ten. Each record succeeds or fails on its own: a failed or throttled record is reported in
`batchItemFailures` and retried by SQS, and its neighbours are kept. The processor runs with a
5-minute timeout and 1,769 MB (one vCPU). The Bedrock call dominates the time per item.

The aggregator reads the feedback table's stream in batches of up to 100 records, gathered for at
most 30 seconds, from `TRIM_HORIZON`, and bisects a failing batch to isolate a poison record. It
runs with a 1-minute timeout and 1,536 MB.

Both read a workspace's status before they write its data (a message or a record of a workspace that is
not `active` is dropped or skipped: [multi-workspace.md](multi-workspace.md), "Export and delete"): one
strongly consistent GetItem of the workspace's `META` (one read request unit), at most once per workspace
per 300 seconds per warm container (30 seconds for one that is not active), on the hot path of each. A
deployment-wide message or record reads nothing new.

The processor also reads each item's erasure tombstone ("Idempotency" above): two strongly
consistent GetItems of voc-aggregates per item it writes (before the enrichment, before the put; one or
two more for a tombstone with no `kind`, as 7.09.05 and earlier wrote them: its job row), and one for an
item it refuses, a duplicate or a replay with no tombstone. They land on `AUDIT#tombstone#{source}`, one
partition per source, the one its erasures write: a burst import of one source reads it twice per
message, at most at the queue's pace (20 invocations, 5 enrichments each, Bedrock's own rate), far under
a partition's 3,000 reads a second.
