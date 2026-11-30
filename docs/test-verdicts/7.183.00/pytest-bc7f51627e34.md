---
item: 7.183.00
test: voc-datalake/lambda/shared/test/test_import_runs_links.py::test_a_dataset_upload_keeps_its_queued_links_on_both_rows_and_answers_them
digest: f67afd08fb13f70b8cce4155288129bc1ec950516b80c72fe4224038df891d45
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
collected 1 item
voc-datalake/lambda/shared/test/test_import_runs_links.py F              [100%]
voc-datalake/lambda/shared/test/test_import_runs_links.py:11: in test_a_dataset_upload_keeps_its_queued_links_on_both_rows_and_answers_them
E   assert None == 250
FAILED voc-datalake/lambda/shared/test/test_import_runs_links.py::test_a_dataset_upload_keeps_its_queued_links_on_both_rows_and_answers_them
========================= 1 failed, 1 warning in 0.33s =========================
```

## Green

After `import_runs.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_import_runs_links.py .              [100%]
========================= 1 passed, 1 warning in 0.29s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_import_runs_links.py .              [100%]
========================= 1 passed, 1 warning in 0.29s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_import_runs_links.py .              [100%]
========================= 1 passed, 1 warning in 0.30s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A dataset upload's run keeps its count on both rows and answers it in the history's view.
- **Real path.** The real function over a recording client or table, the edge.
- **Not a tautology.** The expected ids, counts, files and keys are literals of the test, not values the code under test computed.
- **Fails on the break.** With the count dropped from the view, it answers None (the view assertion).
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Recorded again** by voc-eval/90 at voc-lead's carry of 7.159.00 as 7.183.00 (tree c34a0d85, at b60246511): the same break; the Break, Red and Green above are this run's.
