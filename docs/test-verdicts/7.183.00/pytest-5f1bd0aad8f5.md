---
item: 7.183.00
test: voc-datalake/lambda/processor/test/test_csv_link_batches.py::test_a_batch_links_every_stored_item_to_its_file
digest: 5507673431f5bab1167d90ed8ea9f9d1352c500e3a18063d6e28a764409942ad
verdict: ACCEPT
evaluator: voc-eval/248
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/processor/test/test_csv_link_batches.py::test_a_batch_links_every_stored_item_to_its_file
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` was made equal to the author's commit (5ba581b1e, tree above), on Python 3.15.2, one test file at a time. The author's tree was not edited. Recorded at c0f32e83c, the origin ancestor this release's base (7.158.00) is recorded at.

## Break

The processor's batch never writes the link (`_link_file` not called).

```diff
diff --git a/voc-datalake/lambda/shared/csv_links.py b/voc-datalake/lambda/shared/csv_links.py
--- a/voc-datalake/lambda/shared/csv_links.py
+++ b/voc-datalake/lambda/shared/csv_links.py
@@ -113,7 +113,7 @@
     for source_id in batch.ids:
         key = item_key(scope, batch.source_platform, feedback_item_id(batch.source_platform, source_id))
         try:
-            counts.add(link_file(view, batch.s3_raw_uri, key, bucket))
+            pass
         except (ClientError, BotoCoreError) as error:
             counts.failed += 1
             on_failure(error)
```

## Red

```
collected 1 item
voc-datalake/lambda/processor/test/test_csv_link_batches.py F            [100%]
voc-datalake/lambda/processor/test/test_csv_link_batches.py:43: in test_a_batch_links_every_stored_item_to_its_file
E   AssertionError: assert {'9c77b9d45d2...431c7e': None} == {'9c77b9d45d2...15/up-2.csv'}}
E     
E     Differing items:
E     {'9c77b9d45d211abc7e3d8acf25e7f503': None} != {'9c77b9d45d211abc7e3d8acf25e7f503': {'s3://test-raw-data/raw/csv_upload/2026/01/15/up-2.csv'}}
E     {'f03c6f4754d38bbc7ab9e0932e431c7e': None} != {'f03c6f4754d38bbc7ab9e0932e431c7e': {'s3://test-raw-data/raw/csv_upload/2026/01/15/up-2.csv'}}
E     Use -v to get more diff
FAILED voc-datalake/lambda/processor/test/test_csv_link_batches.py::test_a_batch_links_every_stored_item_to_its_file
========================= 1 failed, 1 warning in 0.82s =========================
```

## Green

After `csv_links.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/processor/test/test_csv_link_batches.py .            [100%]
========================= 1 passed, 1 warning in 0.76s =========================
```

```
collected 1 item
voc-datalake/lambda/processor/test/test_csv_link_batches.py .            [100%]
========================= 1 passed, 1 warning in 0.75s =========================
```

```
collected 1 item
voc-datalake/lambda/processor/test/test_csv_link_batches.py .            [100%]
========================= 1 passed, 1 warning in 0.74s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A batch links every stored item it names to the batch's file.
- **Real path.** The real processor `record_handler` over the suite's moto feedback table, the store edge; nothing of the link path mocked.
- **Not a tautology.** The expected ids, counts, files and keys are literals of the test, not values the code under test computed.
- **Fails on the break.** With the write gone, neither item has the file (the last assertion).
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Recorded again** by voc-eval/90 at voc-lead's carry of 7.159.00 as 7.183.00 (tree c34a0d85, at b60246511): the same break; the Break, Red and Green above are this run's.
- **Recorded again** by voc-eval/91 at voc-lead's carry of 7.164.00 as 7.184.00 (tree b3a2c183, at 5f460b29c; the `.get` edit to the test file moved its digest): the same break; the Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree 645effe9 at 6f7c469d0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Replayed** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.183.00, for its own evaluator, a pick of the carry's seeded audit: the support-change record carried this entry, and its own Break, applied to the files as they are now, is red again at the test's own assertion; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
