---
item: 7.424.00
test: voc-datalake/lambda/jobs/workspace_delete/test/test_engineering_sweep.py::TestTheEngineeringScopesDelete::test_resumes_its_scan_from_its_cursor_across_hand_overs
digest: 0d78f4e6227913b75311a78eb28007a0614e82a99798c41fa0084c78e00078c8
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-l/author
sha: ec9a1890a
tree: cb4199ab3404c268806ffe626a5d501fda623411
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The engineering agents per workspace, 3g3-c Option A, part 3: the engineering scope's workspace's export carries its engineering rows and lists its objects, an erasure reaches both scopes, and the ha…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/workspace_delete/test/test_engineering_sweep.py::TestTheEngineeringScopesDelete::test_resumes_its_scan_from_its_cursor_across_hand_overs
```

## Break

In `voc-datalake/lambda/jobs/workspace_delete/sweeps.py`, `{_STAGE: _ROWS, 'start': following} if following else {_STAGE: _OBJECTS, _OBJECTS: None})` became `{_STAGE: _OBJECTS, _OBJECTS: None})  # voc-eval3 break: the Scan never resumed`. In my scratch tree at train 23's frozen sha (05fd5383d, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/jobs/workspace_delete/sweeps.py b/voc-datalake/lambda/jobs/workspace_delete/sweeps.py
--- a/voc-datalake/lambda/jobs/workspace_delete/sweeps.py
+++ b/voc-datalake/lambda/jobs/workspace_delete/sweeps.py
@@ -1097,7 +1097,7 @@
     if cursor.get(_STAGE) == _ROWS:
         rows, following = engineering_key_page(ctx, cursor.get('start'))
         return Batch([{**row, _STAGE: _ROWS} for row in rows],
-                     {_STAGE: _ROWS, 'start': following} if following else {_STAGE: _OBJECTS, _OBJECTS: None})
+                     {_STAGE: _OBJECTS, _OBJECTS: None})  # voc-eval3 break: the Scan never resumed
     if cursor.get(_STAGE) != _OBJECTS:
         raise ValueError('an engineering cursor names no stage')
     inner = _engineering_object_pages(ctx, cursor.get(_OBJECTS))
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/workspace_delete/test/test_engineering_sweep.py F [100%]
voc-datalake/lambda/jobs/workspace_delete/test/test_engineering_sweep.py:183: in test_resumes_its_scan_from_its_cursor_across_hand_overs
E   AssertionError: assert 'failed' == 'completed'
E     
E     - completed
E     + failed
FAILED voc-datalake/lambda/jobs/workspace_delete/test/test_engineering_sweep.py::TestTheEngineeringScopesDelete::test_resumes_its_scan_from_its_cursor_across_hand_overs
========================= 1 failed, 1 warning in 9.43s =========================
```

## Green

After `sweeps.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/workspace_delete/test/test_engineering_sweep.py . [100%]
========================= 1 passed, 1 warning in 5.30s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/workspace_delete/test/test_engineering_sweep.py . [100%]
========================= 1 passed, 1 warning in 5.36s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/workspace_delete/test/test_engineering_sweep.py . [100%]
========================= 1 passed, 1 warning in 5.32s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

The keys-only Scan resumes from its carried cursor across the job's hand-overs, so a long table is swept whole. Red on this break at its own assertion (1 red in the run). Real path: the job's own code (the delete sweep, the export, the retention erasure) over moto's tables and buckets, the engineering scope set by the setting as the deployment would set it; nothing of the rule under test mocked but the one injected table answer the outside-row case needs. Not a tautology: the expected rows, objects and scopes are the test's own fixtures (the scope's id, `default`, another workspace), never values the code computed. Green 3/3 after the restore; no clock or sleep. Plumbing behind ENGINEERING_WORKSPACE (no deployment sets it): pre-judged on voc-mp-l's patch with its CDK cases too (voc-eval3's 18:05 line) and run again here.
- **Re-recorded** by voc-eval/248 on voc-lead's train 23 (at 05fd5383d) as 7.424.00, for its own evaluator, whose session was not running: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 27 (at a38210c7d) as 7.424.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 36 (at ec9a1890a) as 7.424.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
