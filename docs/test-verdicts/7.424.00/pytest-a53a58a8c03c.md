---
item: 7.424.00
test: voc-datalake/lambda/jobs/workspace_delete/test/test_engineering_sweep.py::TestTheEngineeringScopesDelete::test_resumes_its_scan_from_its_cursor_across_hand_overs
digest: 243ffacaa6a80afc6eb6cdd2f38469e6cc7d0e098da72933b1ba22fba9fecce4
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-l/author
sha: e25cf6149
tree: c3c8540fc1306be5483958bff5eed7c0f6b85998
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
@@ -1175,7 +1175,7 @@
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
========================= 1 failed, 1 warning in 8.60s =========================
```

## Green

After `sweeps.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/workspace_delete/test/test_engineering_sweep.py . [100%]
========================= 1 passed, 1 warning in 4.89s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/workspace_delete/test/test_engineering_sweep.py . [100%]
========================= 1 passed, 1 warning in 4.93s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/workspace_delete/test/test_engineering_sweep.py . [100%]
========================= 1 passed, 1 warning in 5.00s =========================
```

## Reasons

The keys-only Scan resumes from its carried cursor across the job's hand-overs, so a long table is swept whole. Red on this break at its own assertion (1 red in the run). Real path: the job's own code (the delete sweep, the export, the retention erasure) over moto's tables and buckets, the engineering scope set by the setting as the deployment would set it; nothing of the rule under test mocked but the one injected table answer the outside-row case needs. Not a tautology: the expected rows, objects and scopes are the test's own fixtures (the scope's id, `default`, another workspace), never values the code computed. Green 3/3 after the restore; no clock or sleep. Plumbing behind ENGINEERING_WORKSPACE (no deployment sets it): pre-judged on voc-mp-l's patch with its CDK cases too (voc-eval3's 18:05 line) and run again here.
- **Re-recorded** by voc-eval/248 on voc-lead's train 23 (at 05fd5383d) as 7.424.00, for its own evaluator, whose session was not running: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 27 (at a38210c7d) as 7.424.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 36 (at ec9a1890a) as 7.424.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.424.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.424.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149, tree c3c8540f): train 7.616.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
