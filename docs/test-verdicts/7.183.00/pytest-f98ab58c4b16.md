---
item: 7.183.00
test: voc-datalake/lambda/api/test/test_csv_dataset_links.py::test_a_250_row_upload_with_no_change_sends_3_link_messages
digest: e4d4b6c1a55577585731e4cf5b063f823cfb6fc484fa8ec66b21abf20089b265
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-b/author
sha: 688a5a0a4
tree: a543effef35e2650fe5631fe1cc747d900fbf677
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
@@ -565,7 +565,7 @@
 
 #: The most ids one ``csv_links`` message carries (7.183.00, shared/csv_links.py): 100 ids of at most
 #: ``MAX_ID_LENGTH`` characters stay far under SQS's 256 KiB message limit.
-MAX_LINK_BATCH_IDS = 100
+MAX_LINK_BATCH_IDS = 101
 
 
 class CsvLinkBatch(BaseModel):
```

## Red

```
__________ test_a_250_row_upload_with_no_change_sends_3_link_messages __________
<scratch>/voc-datalake/lambda/api/test/test_csv_dataset_links.py:50: in test_a_250_row_upload_with_no_change_sends_3_link_messages
    assert [len(batch['ids']) for batch in links] == [100, 100, 50]
E   assert [101, 101, 48] == [100, 100, 50]
E     
E     At index 0 diff: 101 != 100
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_csv_dataset_links.py::test_a_250_row_upload_with_no_change_sends_3_link_messages
============================== 1 failed in 1.52s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_csv_dataset_links.py::test_a_250_row_upload_with_no_change_sends_3_link_messages
============================== 1 passed in 1.31s ===============================
```

```
============================== 1 passed in 1.24s ===============================
```

```
============================== 1 passed in 1.04s ===============================
```

## Reasons

- **Tests the item.** 250 unchanged rows are queued as batches of 100, 100 and 50, carrying only the source, the ids and the file.
- **Real path.** The real manual-import route over the suite's moto table and a recording SQS client, the queue edge; the archive's URI patched in.
- **Not a tautology.** The expected ids, counts, files and keys are literals of the test, not values the code under test computed.
- **Fails on the break.** With 101, the batches are 101, 101 and 48.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Recorded again** by voc-eval/90 at voc-lead's carry of 7.159.00 as 7.183.00 (tree c34a0d85, at b60246511): the same break; the Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.183.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
