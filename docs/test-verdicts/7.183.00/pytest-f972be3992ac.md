---
item: 7.183.00
test: voc-datalake/lambda/processor/test/test_csv_link_batches.py::test_a_batch_never_writes_another_scopes_item_nor_a_file_that_is_no_upload_of_its_own
digest: 6016bb35acaa48cf471294a035b7e20ba57d16e111aeb18100c9b9f04181909d
verdict: ACCEPT
evaluator: voc-eval/91
author: voc-mp-b/author
sha: 5f460b29c
tree: b3a2c18365ecd89c7227c3855b8becebb375d385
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/processor/test/test_csv_link_batches.py::test_a_batch_never_writes_another_scopes_item_nor_a_file_that_is_no_upload_of_its_own
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` was made equal to the author's commit (5ba581b1e, tree above), on Python 3.15.2, one test file at a time. The author's tree was not edited. Recorded at c0f32e83c, the origin ancestor this release's base (7.158.00) is recorded at.

## Break

The processor links any URI (the `linkable` check gone).

```diff
diff --git a/voc-datalake/lambda/processor/handler.py b/voc-datalake/lambda/processor/handler.py
--- a/voc-datalake/lambda/processor/handler.py
+++ b/voc-datalake/lambda/processor/handler.py
@@ -806,7 +806,7 @@
     conditional write, never creating the item; a refused condition (no item, linked already, its own file) adds
     nothing, one refused because the set is full marks the item ``linked_files_more`` (a second conditional write,
     once). Any other failure raises (``ClientError``, ``BotoCoreError``)."""
-    if not isinstance(uri, str) or not raw_file_links.linkable(key, uri, os.environ.get('RAW_DATA_BUCKET', '')):
+    if not isinstance(uri, str):
         return
     view = table_view(scope, feedback_table)
     try:
```

## Red

```
collected 1 item
voc-datalake/lambda/processor/test/test_csv_link_batches.py F            [100%]
voc-datalake/lambda/processor/test/test_csv_link_batches.py:74: in test_a_batch_never_writes_another_scopes_item_nor_a_file_that_is_no_upload_of_its_own
E   AssertionError: assert 'also_in_files' not in {'pk': 'SOURCE#manual_import', 'sk': 'FEEDBACK#64c53abae95b594e066e01db4e142477', 'gsi1pk': 'DATE#2026-11-30', 'gsi1sk': '2026-11-30T12:00:00.495243+00:00#64c53abae95b594e066e01db4e142477', ...}
FAILED voc-datalake/lambda/processor/test/test_csv_link_batches.py::test_a_batch_never_writes_another_scopes_item_nor_a_file_that_is_no_upload_of_its_own
========================= 1 failed, 1 warning in 0.65s =========================
```

## Green

After `handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/processor/test/test_csv_link_batches.py .            [100%]
========================= 1 passed, 1 warning in 0.61s =========================
```

```
collected 1 item
voc-datalake/lambda/processor/test/test_csv_link_batches.py .            [100%]
========================= 1 passed, 1 warning in 0.61s =========================
```

```
collected 1 item
voc-datalake/lambda/processor/test/test_csv_link_batches.py .            [100%]
========================= 1 passed, 1 warning in 0.60s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A batch never links a file that is no upload of the item's own scope, nor writes another workspace's item.
- **Real path.** The real processor `record_handler` over the suite's moto feedback table, the store edge; nothing of the link path mocked.
- **Not a tautology.** The expected ids, counts, files and keys are literals of the test, not values the code under test computed.
- **Fails on the break.** With the check gone, the other workspace's file is linked to the item.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged again** by voc-eval/57 on tree 775aa44a (the test file or a suite it imports changed, so its digest moved): the Break, Red and Green above are that run's, made in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Recorded again** by voc-eval/90 at voc-lead's carry of 7.159.00 as 7.183.00 (tree c34a0d85, at b60246511): the same break; the Break, Red and Green above are this run's.
- **Recorded again** by voc-eval/91 at voc-lead's carry of 7.164.00 as 7.184.00 (tree b3a2c183, at 5f460b29c; the `.get` edit to the test file moved its digest): the same break; the Break, Red and Green above are this run's.
