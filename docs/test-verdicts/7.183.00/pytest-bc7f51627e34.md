---
item: 7.183.00
test: voc-datalake/lambda/shared/test/test_import_runs_links.py::test_a_dataset_upload_keeps_its_queued_links_on_both_rows_and_answers_them
digest: 81b95bb74c856eb30806caea7f678d64b2467c099b8fcb4a4ee8f61483d31de8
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_import_runs_links.py::test_a_dataset_upload_keeps_its_queued_links_on_both_rows_and_answers_them
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` was made equal to the author's commit (5ba581b1e, tree above), on Python 3.15.2, one test file at a time. The author's tree was not edited. Recorded at c0f32e83c, the origin ancestor this release's base (7.158.00) is recorded at.

## Break

The history's view drops the count (`links_queued` always None).

```diff
diff --git a/voc-datalake/lambda/shared/import_runs.py b/voc-datalake/lambda/shared/import_runs.py
--- a/voc-datalake/lambda/shared/import_runs.py
+++ b/voc-datalake/lambda/shared/import_runs.py
@@ -249,7 +249,7 @@
         'raw_s3_key': optional['raw_s3_key'] or None,
         'radar_brand': optional['radar_brand'] or None,
         # (7.183.00) a CSV dataset upload's unchanged rows linked to its file; null for every other run
-        'links_queued': as_count(item['links_queued']) if 'links_queued' in item else None,
+        'links_queued': None,
     }
     if detail:
         view['warnings'] = _messages(item.get('warnings'))
```

## Red

```
__ test_a_dataset_upload_keeps_its_queued_links_on_both_rows_and_answers_them __
<scratch>/voc-datalake/lambda/shared/test/test_import_runs_links.py:11: in test_a_dataset_upload_keeps_its_queued_links_on_both_rows_and_answers_them
    assert import_runs.run_view(summary)['links_queued'] == 250
E   assert None == 250
FAILED <scratch>/voc-datalake/lambda/shared/test/test_import_runs_links.py::test_a_dataset_upload_keeps_its_queued_links_on_both_rows_and_answers_them
============================== 1 failed in 0.51s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_import_runs_links.py::test_a_dataset_upload_keeps_its_queued_links_on_both_rows_and_answers_them
============================== 1 passed in 0.58s ===============================
```

```
============================== 1 passed in 0.58s ===============================
```

```
============================== 1 passed in 0.39s ===============================
```

## Reasons

- **Tests the item.** A dataset upload's run keeps its count on both rows and answers it in the history's view.
- **Real path.** The real function over a recording client or table, the edge.
- **Not a tautology.** The expected ids, counts, files and keys are literals of the test, not values the code under test computed.
- **Fails on the break.** With the count dropped from the view, it answers None (the view assertion).
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Recorded again** by voc-eval/90 at voc-lead's carry of 7.159.00 as 7.183.00 (tree c34a0d85, at b60246511): the same break; the Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.183.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
