---
item: 7.183.00
test: voc-datalake/lambda/api/test/test_csv_links_end_to_end.py::test_a_re_upload_of_the_same_file_links_its_stored_rows_to_the_new_file
digest: 01ec9ee36ab01cd9cc01ee1310fadb413f2d8d040f062b15385ebe3210e22145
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_csv_links_end_to_end.py::test_a_re_upload_of_the_same_file_links_its_stored_rows_to_the_new_file
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` was made equal to the author's commit (5ba581b1e, tree above), on Python 3.15.2, one test file at a time. The author's tree was not edited. Recorded at c0f32e83c, the origin ancestor this release's base (7.158.00) is recorded at.

## Break

The upload queues no link (the `_queue_links` call dropped).

```diff
diff --git a/voc-datalake/lambda/api/manual_import_handler.py b/voc-datalake/lambda/api/manual_import_handler.py
--- a/voc-datalake/lambda/api/manual_import_handler.py
+++ b/voc-datalake/lambda/api/manual_import_handler.py
@@ -949,7 +949,7 @@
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
collected 1 item
voc-datalake/lambda/api/test/test_csv_links_end_to_end.py F              [100%]
voc-datalake/lambda/api/test/test_csv_links_end_to_end.py:41: in test_a_re_upload_of_the_same_file_links_its_stored_rows_to_the_new_file
E   AssertionError: assert [] == [['csv_links']]
E     
E     Right contains one more item: ['csv_links']
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_csv_links_end_to_end.py::test_a_re_upload_of_the_same_file_links_its_stored_rows_to_the_new_file
========================= 1 failed, 1 warning in 0.78s =========================
```

## Green

After `manual_import_handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_csv_links_end_to_end.py .              [100%]
========================= 1 passed, 1 warning in 0.76s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_csv_links_end_to_end.py .              [100%]
========================= 1 passed, 1 warning in 0.73s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_csv_links_end_to_end.py .              [100%]
========================= 1 passed, 1 warning in 0.74s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A re-upload of the same file queues one batch, and the processor links both stored rows to the new file.
- **Real path.** The real manual-import route and the real processor `record_handler` sharing one moto feedback table; the archive's URI patched in.
- **Not a tautology.** The expected ids, counts, files and keys are literals of the test, not values the code under test computed.
- **Fails on the break.** With no link queued, nothing is delivered (the first assertion).
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Recorded again** by voc-eval/90 at voc-lead's carry of 7.159.00 as 7.183.00 (tree c34a0d85, at b60246511): the same break; the Break, Red and Green above are this run's.
