---
item: 7.341.00
test: voc-datalake/lambda/design_capture/test_design_capture_worker.py::TestAWorkspacesWebsiteReference::test_a_workspace_that_is_not_active_is_never_captured
digest: f12c9efc7d5a153e5f326853564a4c6fc22b7ee765b3f41875f54b63b8078e97
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-i/author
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

Company context per workspace, follow-ups 2, behind the projects' switch: the settings worker reads a workspace's design-tool tokens, strictly, only for a reference kind that uses them (Figma, GitHub), so an upload's refresh never fails on an unreadable token store; and no design worker (the settings worker's refresh, voc-design-capture's capture and its logo render) writes anything in a workspace that is not active: each checks the workspace's META status first, skips without a status check (fail closed), and fails on a status read that fails.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/design_capture/test_design_capture_worker.py::TestAWorkspacesWebsiteReference::test_a_workspace_that_is_not_active_is_never_captured
```

## Break

The capture's own check dropped (`… and False` on its `workspace_may_be_written` guard in `design_capture/capture_worker.py`). In my scratch tree at train 4's frozen sha (4346cfeed, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/design_capture/capture_worker.py b/voc-datalake/lambda/design_capture/capture_worker.py
--- a/voc-datalake/lambda/design_capture/capture_worker.py
+++ b/voc-datalake/lambda/design_capture/capture_worker.py
@@ -406,7 +406,7 @@
     except ValueError:
         logger.warning('Design capture skipped (the event names no valid workspace)')
         return {'status': 'skipped'}
-    if not workspace_may_be_written(workspace, deps.workspace_active):
+    if not workspace_may_be_written(workspace, deps.workspace_active) and False:
         logger.info('Design capture skipped (the workspace is not active)')
         return {'status': 'skipped'}
     item = _target(deps, event.get('ref_id'), workspace)
```

## Red

```
collected 1 item
voc-datalake/lambda/design_capture/test_design_capture_worker.py F       [100%]
voc-datalake/lambda/design_capture/test_design_capture_worker.py:507: in test_a_workspace_that_is_not_active_is_never_captured
E   AssertionError: assert ({'status': 'ready'}, [120]) == ({'status': 'skipped'}, [])
E     
E     At index 0 diff: {'status': 'ready'} != {'status': 'skipped'}
E     Use -v to get more diff
FAILED voc-datalake/lambda/design_capture/test_design_capture_worker.py::TestAWorkspacesWebsiteReference::test_a_workspace_that_is_not_active_is_never_captured
========================= 1 failed, 1 warning in 0.61s =========================
```

## Green

After `capture_worker.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/design_capture/test_design_capture_worker.py .       [100%]
========================= 1 passed, 1 warning in 0.49s =========================
```

```
collected 1 item
voc-datalake/lambda/design_capture/test_design_capture_worker.py .       [100%]
========================= 1 passed, 1 warning in 0.48s =========================
```

```
collected 1 item
voc-datalake/lambda/design_capture/test_design_capture_worker.py .       [100%]
========================= 1 passed, 1 warning in 0.48s =========================
```

## Reasons

voc-design-capture's capture for a workspace that is not active opens no browser session and writes no object or row (the browser kit faked at its edge, the tables in moto). Red when the capture's check is dropped (and on D1).
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149, tree c3c8540f), for its own evaluator, voc-eval3: train 7.616.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
