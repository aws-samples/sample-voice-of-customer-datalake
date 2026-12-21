---
item: 7.183.00
test: voc-datalake/lambda/api/test/test_csv_links_end_to_end.py::test_a_re_upload_of_the_same_file_links_its_stored_rows_to_the_new_file
digest: 6c0afc8d732a094763f75f49604a841d6013ee1fac342a85fc3fe9c03b077ed9
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-b/author
sha: 70aceb5cd9e9613eff1765b11ce6f6ffed48688f
tree: 69bf83bb54e30fe296468f5ef8c8620fbc6330ae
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_csv_links_end_to_end.py::test_a_re_upload_of_the_same_file_links_its_stored_rows_to_the_new_file
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` was made equal to the author's commit (5ba581b1e, tree above), on Python 3.15.2, one test file at a time. The author's tree was not edited. Recorded at c0f32e83c, the origin ancestor this release's base (7.158.00) is recorded at.

## Break

The upload queues no link (the `_queue_links` call dropped).

```diff
diff --git a/voc-datalake/lambda/api/manual_import_handler.py b/voc-datalake/lambda/api/manual_import_handler.py
--- a/voc-datalake/lambda/api/manual_import_handler.py
+++ b/voc-datalake/lambda/api/manual_import_handler.py
@@ -1036,7 +1036,7 @@
     s3_uri = stamp_file_archive(messages, mode, lambda: _archive_csv_file(
         csv_text, job_id, user_id, default_source, profile['id'], now, scope))
     imported_count, send_errors = _send_items_to_sqs(messages, context=context)
-    links_queued, link_errors = _queue_links(plan, profile['id'], s3_uri, context)
+    links_queued, link_errors = 0, []
 
     result: dict = {
         'success': True,
```

## Red

```
___ test_a_re_upload_of_the_same_file_links_its_stored_rows_to_the_new_file ____
<scratch>/voc-datalake/lambda/api/test/test_csv_links_end_to_end.py:43: in test_a_re_upload_of_the_same_file_links_its_stored_rows_to_the_new_file
    assert [list(message) for message in delivered] == [[CSV_LINKS]]
E   AssertionError: assert [] == [['csv_links']]
E     
E     Right contains one more item: ['csv_links']
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_csv_links_end_to_end.py::test_a_re_upload_of_the_same_file_links_its_stored_rows_to_the_new_file
============================== 1 failed in 2.12s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_csv_links_end_to_end.py::test_a_re_upload_of_the_same_file_links_its_stored_rows_to_the_new_file
============================== 1 passed in 2.02s ===============================
```

```
============================== 1 passed in 2.06s ===============================
```

```
============================== 1 passed in 2.06s ===============================
```

## Reasons

- **Tests the item.** A re-upload of the same file queues one batch, and the processor links both stored rows to the new file.
- **Real path.** The real manual-import route and the real processor `record_handler` sharing one moto feedback table; the archive's URI patched in.
- **Not a tautology.** The expected ids, counts, files and keys are literals of the test, not values the code under test computed.
- **Fails on the break.** With no link queued, nothing is delivered (the first assertion).
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Recorded again** by voc-eval/90 at voc-lead's carry of 7.159.00 as 7.183.00 (tree c34a0d85, at b60246511): the same break; the Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree 69bf83bb at 70aceb5cd9e9613eff1765b11ce6f6ffed48688f (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
