# Import History

Every import writes one **run record**: who imported what, from which file, how many rows landed,
and the warnings and errors the import returned. Administrators read the records in the
**Import history** section at the bottom of the Data sources page (`/scrapers`), and through two
admin-only API routes. Records are kept for good: an audit trail does not expire. (Records written
by releases before 5.76.00 carried a 90-day `ttl`; `scripts/retention/remove_ttl.py --apply` removes it, see Storage.)

The record is an audit trail: reading it changes nothing. To run one S3 import file through the
ingestor again, see [data-lake-structure.md → Reprocessing a file](data-lake-structure.md#reprocessing-a-file).

## What writes a record

| Entry point | Method | Source label | Actor |
|---|---|---|---|
| `POST /scrapers/manual/confirm` (paste a review page, then confirm) | `paste` | the detected origin (for example a review site's domain) | the caller's Cognito sub and email |
| `POST /scrapers/manual/csv-upload` | `csv` | the upload's `default_source` (default `csv_upload`) | the caller |
| `POST /scrapers/manual/json-upload` | `json` | the source profile id (`manual_import` by default) | the caller |
| The AI assistant's `import_reviews` (it calls json-upload with `import_origin: 'assistant'`) | `assistant` | the source name the user gave (`source_label`, at most 120 characters, control characters removed; the profile id when blank) | the approving user |
| A file dropped in the S3 import bucket (`plugins/s3_import`), one record per file | `s3` | `S3 - <folder>` | `s3-upload` (the bucket trigger does not know who uploaded the file) |
| `POST /feedback-forms/{id}/import` (a survey export's rows, the import wizard), one record per call | `form` | the imported form's name | the caller (an admin acting as themselves) |

On json-upload the `assistant` method and its label are **client-reported**: the route records
what the request says (`import_origin`, `source_label`) and cannot verify that the AI assistant sent
it. Read them as an audit hint, not proof; the actor and the archived raw file are what the server
knows. A `source_label` without `import_origin: 'assistant'` is ignored. This is by design (the owner's decision of
2026-12-26): the label is a convenience for the history's reader; who acted is the server's own fact, and no
authorization decision rests on the method.

Warnings and errors never quote a cell or field value (a rating cell can hold review text or an email
address, and the record outlives the source's retention and erasure): they name the row, the column
and the reason only. An S3 import's parse error names the error class, or for an unreadable JSON file the
line and column. Rows are numbered the same way everywhere: data rows from 1, the header not counted.

A request refused with a 400 (no `text` column, a JSON item without an id, a file over the size
limit on the REST routes) imports nothing and writes no record: the response is the whole outcome.
An S3 file that is empty, over 50 MB, or cannot be parsed at all writes a `failed` record with the
reason, because nobody sees a response for it. A file with another extension than `.csv`, `.json` or `.jsonl` is
never handed to the import: the bucket notifies it of those three alone, and the S3 import explorer refuses any other
upload or reprocess. One that reaches it anyway (an event made by hand) writes a `failed` record, "unsupported file
type", unread (8.00.00).

## The record

| Field | Meaning |
|---|---|
| `run_id` | A UUID. For CSV and JSON uploads it is also the name of the archived raw file (`raw/csv_upload/…/{run_id}.csv`). |
| `method` | `paste`, `csv`, `json`, `s3`, `assistant` or `form` |
| `source`, `source_id` | The label above, and the source profile the rows were filed under |
| `actor`, `actor_email` | Cognito sub and email of the caller; `s3-upload` and an empty email for the bucket trigger |
| `started_at`, `finished_at` | ISO 8601, UTC |
| `counts` | `received` (rows in the input), `imported` (accepted by the processing queue), `skipped` (empty text, a parse error, or dropped by the source's PII policy), `duplicate` (the same row twice in one CSV), `failed` (rows the queue refused) |
| `status` | `partial` when some rows failed and others were imported; `failed` when rows failed and none was imported, or when nothing was imported and the run recorded an error (an unreadable, empty or oversized file); else `completed`. Skipped and duplicate rows are expected and each carries a warning, so a file whose rows were all skipped (or that has no data rows) is `completed` with 0 imported. |
| `warnings`, `errors` | Detail only. At most 200 of each, each at most 300 characters; `warning_count` / `error_count` are the full counts and `truncated` is true when anything was cut |
| `raw_s3_key` | The archived input (`s3://…`), which has every row; empty when the source policy keeps no whole raw file (redaction, summary-only, or a retention window, which keeps one copy per item) |
| `radar_brand` | Set when the upload went to a [Radar](radar.md) brand instead of our own feedback |
| `links_queued` | A CSV dataset upload's unchanged rows whose link to the archived file was queued: what an erasure of their items will find. Null for any other run; 0 when the upload archived no whole file |

A CSV upload's response shows the first 20 warnings; the record keeps up to 200.

## Storage

In `voc-aggregates`, two rows per run, with no `ttl` (kept while the platform runs):

| pk | sk | Holds |
|---|---|---|
| `IMPORT_RUN` | `{started_at}#{run_id}` | The summary: every field except `warnings` and `errors`, so the newest-first listing reads small rows |
| `IMPORT_RUN#{run_id}` | `RUN` | The detail: the summary fields plus `warnings` and `errors` |

A run in a workspace ([multi-workspace.md](multi-workspace.md)) writes the same two rows under `WS#{ws}#IMPORT_RUN`
and `WS#{ws}#IMPORT_RUN#{run_id}`, and the history routes read them in that workspace. That covers a manual or form
import sent with `X-Workspace-Id` ([import-wizard.md](import-wizard.md#in-a-workspace)), and an S3 import run, which
starts when a workspace's admin uploads a file to the workspace's folder of the import bucket, or reprocesses one,
through the S3 import API with `X-Workspace-Id` ([data-lake-structure.md](data-lake-structure.md#s3-import-bucket)).
A workspace's file that lands while the workspace does not have the S3 import on is recorded unread, `failed` with
the error "skipped: plugin paused …", and kept in the bucket ([multi-workspace.md](multi-workspace.md)).

The detail row is written first, so a listed run always has a detail. One partition holds every
summary row; imports are a few per day, far below a partition's write limit. A row written by a
release before 5.76.00 carries a `ttl` 90 days after its run finished, and DynamoDB deletes it then
(up to a few days late; the routes hide a row past its `ttl`); the last of them expire around 2027-01-31. Since
8.00.00 `scripts/retention/remove_ttl.py --apply` removes that `ttl` from the `IMPORT_RUN` and `IMPORT_RUN#{run_id}`
rows (a dry run first; [Deployment → Upgrading from a release with a 90-day TTL](deployment.md)); run it after the
upgrade, before the end of January 2027, or those rows go.

Writing the record never fails an import. A DynamoDB error is logged as a warning
(`Import run record not written`) and the import answers as before. The writer is
`lambda/shared/import_runs.py`, shared by the manual-import Lambda and the S3 import ingestor,
which both have read/write access to `voc-aggregates`.

## API

Both routes are on the manual-import Lambda and admin-only, like every `/scrapers/manual/*` route. A
request that sends `X-Workspace-Id` lists that workspace's runs (`WS#{ws}#IMPORT_RUN`, its admins only); one that
sends none, the deployment's as before ([import-wizard.md](import-wizard.md)).

| Method | Path | Answer |
|---|---|---|
| GET | `/scrapers/manual/history?limit=&cursor=` | `{runs: [summary…], next_cursor}`, newest first; `limit` 1-100 (default 25); pass `next_cursor` back as `cursor` for the next page. 400 for a non-numeric `limit` or a cursor from elsewhere |
| GET | `/scrapers/manual/history/{run_id}` | `{run: detail}`; 404 when the run is unknown or expired |

The AI assistant reads the list through `list_import_runs` (administrators, on the chat, scrapers and Radar
pages): the summaries without `actor`, `actor_email` and `raw_s3_key`, at most 25, as the caller.

## Not included, and why

- **Feedback-form submissions.** Each submission is already its own stored record, readable at
  `GET /feedback-forms/{id}/submissions`; one run record per submission would duplicate it.
- **Scheduled plugin runs and scraper runs.** They are collection, not imports, and already have
  their own run rows: `SOURCE_RUN#{source}` (manual "Run now" of a plugin) and `SCRAPER_RUN#{id}`
  (`GET /scrapers/{id}/status`, latest run only); a run in a workspace writes `WS#{ws}#SOURCE_RUN#{source}` and
  `WS#{ws}#SCRAPER_RUN#{id}`, which the same routes read for a request sent with that workspace's `X-Workspace-Id`.

To find which run created a feedback item, use the archived raw file for CSV and JSON uploads
(`raw_s3_key`), the item's `manual_import_job_id` for pastes, `metadata.form_import_run` for a survey import's
responses, and since 8.00.00 an S3 import's `import_run_id` (the run's `run_id`; with `import_file_uri`, the kept copy
of its file, when the source keeps whole files); other items do not carry a `run_id`.
