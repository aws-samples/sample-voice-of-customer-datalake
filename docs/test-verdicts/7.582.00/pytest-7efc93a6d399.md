---
item: 7.582.00
test: voc-datalake/lambda/jobs/retention/test/test_engineering_objects_erasure.py::TestACopyUnderDefaultsId::test_its_objects_go_and_its_workspaces_exports_are_swept
digest: 9453616e19a414638468968996a1488cd4c6bf211842c9e06d5b2f6cc230dd2d
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/3g3c
sha: ad1817090
tree: 87e705c50b340f4664233ffac52dda7db33f68ae
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The engineering bucket's erasure, part A (the owner's "Build it first", 2026-12-12; the Mac's answers of 2026-12-13 under the owner's "decide as recommended"; TENETS.md D5): an erasure by email delet…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_engineering_objects_erasure.py::TestACopyUnderDefaultsId::test_its_objects_go_and_its_workspaces_exports_are_swept
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 58's tip with its staged landing fix, nothing overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at ad1817090.

## Break

a reached run in a workspace's scope no longer notes that workspace for the exports sweep.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/engineering_actors.py b/voc-datalake/lambda/jobs/retention/engineering_actors.py
--- a/voc-datalake/lambda/jobs/retention/engineering_actors.py
+++ b/voc-datalake/lambda/jobs/retention/engineering_actors.py
@@ -368,7 +368,7 @@
     run_id = part['runs'][0].rsplit('#', 1)[-1]
     if is_workspace_id(walked):
         # Its exports may hold copies of these objects: noted (closed at once, swept in the exports phase) first.
-        exports.note_workspace(run, scope_from_message({WORKSPACE_FIELD: walked}), tables['aggregates'])
+        pass  # voc-eval break
     if state['prefixes']:
         return _prefix_step(run, view, walked, run_id, part, state, objects, started)
     if not state['children']:
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_engineering_objects_erasure.py F [100%]
voc-datalake/lambda/jobs/retention/test/test_engineering_objects_erasure.py:390: in test_its_objects_go_and_its_workspaces_exports_are_swept
E   assert [{'ETag': '"a...ce.zip', ...}] == []
E     
E     Left contains one more item: {'ETag': '"adcdbd79a8d84175c229b192aadc02f2"', 'Size': 3, 'StorageClass': 'STANDARD', 'Key': 'ws/ws_01JD8X6V3KQ0Z5R7T9W2M4N6PA/exports/exp_1/workspace.zip', ...}
E     Use -v to get more diff
FAILED voc-datalake/lambda/jobs/retention/test/test_engineering_objects_erasure.py::TestACopyUnderDefaultsId::test_its_objects_go_and_its_workspaces_exports_are_swept
========================= 1 failed, 1 warning in 0.76s =========================
```

## Green

After `engineering_actors.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_engineering_objects_erasure.py . [100%]
========================= 1 passed, 1 warning in 0.72s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_engineering_objects_erasure.py . [100%]
========================= 1 passed, 1 warning in 0.72s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_engineering_objects_erasure.py . [100%]
========================= 1 passed, 1 warning in 0.75s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Its objects go and its workspaces exports are swept.
- **Real path.** The real retention handler's engineering objects walk (lambda/jobs/retention/engineering_objects.py, engineering_actors.py) runs over moto's tables and versioned bucket; only the clock is a stand-in.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (a reached run in a workspace's scope no longer notes that workspace for the exports sweep), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 58 as 7.582.00 (at ad1817090 with its staged landing fix, tree 87e705c5), the first record of this test. The Break, Red and Green above are this run's. Pre-judged GO by voc-eval/248 on bee37161e (as 7.604.00, working), on this same break or its refit.
