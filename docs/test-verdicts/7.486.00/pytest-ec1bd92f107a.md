---
item: 7.486.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py::test_a_summary_whose_detail_is_still_in_the_deployment_waits_and_keeps_both
digest: 12b40d29140ff3ca15bf18a5e0d1e5a792bf230ae9cf1907af8b88945ddf7da0
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-h
sha: 90e5b3a68
tree: 054bc08940babfcf88ac8e2c3c2bfb9d2764de35
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M3, slice M3-3b, part 3b-3a: M3's delta expires import_runs' copies whose source expired on its ttl, a run's summary only with its detail.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py::test_a_summary_whose_detail_is_still_in_the_deployment_waits_and_keeps_both
```

## Break

In `voc-datalake/scripts/workspaces/migrate_copy.py`, `waiting += 1  # counted with the page's end, so a redone page never counts it twice` became `waiting += 1; counts['import_runs#detail_waiting'] = counts.get('import_runs#detail_waiting', 0) + 1  # voc-eval3 break`. In my scratch tree at train 32's frozen sha (07e3d7e4e) with the landing fixes staged (tree 5f4804ab, the staged files copied in and checked equal to the index); restored and checked byte for byte. Taken for voc-eval (the Mac's 04:22).

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -4044,7 +4044,7 @@
             taken |= _project_objects_first(store, ws, table, copy, counts, (held, noted, run))
         detail = _with_detail_first(store, ws, table, copy, run[2]) if family == 'import_runs' else True
         if detail is False:
-            waiting += 1  # counted with the page's end, so a redone page never counts it twice
+            waiting += 1; counts['import_runs#detail_waiting'] = counts.get('import_runs#detail_waiting', 0) + 1  # voc-eval3 break
             continue
         if isinstance(detail, tuple):  # expired with its summary: counted once, never again on this page
             taken.add(detail)
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py F        [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py:391: in test_a_summary_whose_detail_is_still_in_the_deployment_waits_and_keeps_both
E   AssertionError: assert ('ready', {},...ort_runs': 2}) == ('ready', {},...ort_runs': 1})
E     
E     At index 2 diff: {'import_runs': 2} != {'import_runs': 1}
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py::test_a_summary_whose_detail_is_still_in_the_deployment_waits_and_keeps_both
========================= 1 failed, 1 warning in 1.19s =========================
```

## Green

After `migrate_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py .        [100%]
========================= 1 passed, 1 warning in 1.11s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py .        [100%]
========================= 1 passed, 1 warning in 1.20s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py .        [100%]
========================= 1 passed, 1 warning in 1.31s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

The ttl sweep took the summary's source, not the detail's yet: the summary is never removed before its detail (an orphan the hard delete and the export could not find), counted ``waiting``; its own ttl removes it later. Real path: M3's delta-gone step (scripts/workspaces/migrate_copy.py) over moto's tables through the store's real wiring; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by another evaluator on the helper's own commit; these breaks are mine, written here on the carried code.
- **Re-recorded** by voc-eval3/1: train 34's frozen sha (740b2ee67, nothing staged): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 37 (at a4ac625fb) as 7.486.00, for its own evaluator, whose session has ended (voc-lead's split of train 37 gives 7.517.00's moved entries to voc-eval): a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 38 (at ecf475a6b) as 7.486.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 39 (at b00a9ee68) as 7.486.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 41 (at e95dcaafd) as 7.486.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 42 (at 90e5b3a68) as 7.486.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
