---
item: 7.183.00
test: voc-datalake/lambda/api/test/test_csv_dataset_links.py::test_a_250_row_upload_with_no_change_sends_3_link_messages
digest: 2b4aa83af882dfcd8e3c5048821808f58ef6e77bc2296edd1509b75590c6ca91
verdict: ACCEPT
evaluator: voc-eval/90
author: voc-mp-b/author
sha: b60246511
tree: c34a0d85a76c501f7a98c7bf80b856c53b4ae8ac
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A CSV dataset upload's unchanged rows link the file it archived: the API queues one `csv_links` message per batch of 100 of their ids (the source, the ids, the file's URI; no key, no text), under the request's workspace; the processor links each stored item's `also_in_files` with the conditional write a skipped duplicate uses (never creating an item, nothing twice, keys derived from the message's workspace, source and id, a failed write failing the message after every id was tried); the count (`links_queued`) is in the answer and the import history, a refused batch left out of it and said.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_csv_dataset_links.py::test_a_250_row_upload_with_no_change_sends_3_link_messages
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` was made equal to the author's commit (5ba581b1e, tree above), on Python 3.15.2, one test file at a time. The author's tree was not edited. Recorded at c0f32e83c, the origin ancestor this release's base (7.158.00) is recorded at.

## Break

The batch size is 101, not 100.

```diff
diff --git a/voc-datalake/lambda/shared/ingest_schemas.py b/voc-datalake/lambda/shared/ingest_schemas.py
--- a/voc-datalake/lambda/shared/ingest_schemas.py
+++ b/voc-datalake/lambda/shared/ingest_schemas.py
@@ -552,7 +552,7 @@
 
 #: The most ids one ``csv_links`` message carries (7.183.00, shared/csv_links.py): 100 ids of at most
 #: ``MAX_ID_LENGTH`` characters stay far under SQS's 256 KiB message limit.
-MAX_LINK_BATCH_IDS = 100
+MAX_LINK_BATCH_IDS = 101
 
 
 class CsvLinkBatch(BaseModel):
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_csv_dataset_links.py F                 [100%]
voc-datalake/lambda/api/test/test_csv_dataset_links.py:50: in test_a_250_row_upload_with_no_change_sends_3_link_messages
E   assert [101, 101, 48] == [100, 100, 50]
E     
E     At index 0 diff: 101 != 100
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_csv_dataset_links.py::test_a_250_row_upload_with_no_change_sends_3_link_messages
========================= 1 failed, 1 warning in 0.93s =========================
```

## Green

After `ingest_schemas.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_csv_dataset_links.py .                 [100%]
========================= 1 passed, 1 warning in 0.89s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_csv_dataset_links.py .                 [100%]
========================= 1 passed, 1 warning in 0.88s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_csv_dataset_links.py .                 [100%]
========================= 1 passed, 1 warning in 0.89s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** 250 unchanged rows are queued as batches of 100, 100 and 50, carrying only the source, the ids and the file.
- **Real path.** The real manual-import route over the suite's moto table and a recording SQS client, the queue edge; the archive's URI patched in.
- **Not a tautology.** The expected ids, counts, files and keys are literals of the test, not values the code under test computed.
- **Fails on the break.** With 101, the batches are 101, 101 and 48.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Recorded again** by voc-eval/90 at voc-lead's carry of 7.159.00 as 7.183.00 (tree c34a0d85, at b60246511): the same break; the Break, Red and Green above are this run's.
