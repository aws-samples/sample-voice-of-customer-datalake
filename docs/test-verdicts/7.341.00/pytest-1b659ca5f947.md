---
item: 7.341.00
test: voc-datalake/lambda/design_capture/test_design_capture_worker.py::TestAWorkspacesWebsiteReference::test_a_workspace_that_is_not_active_is_never_captured
digest: ab8ce0ed218466a87700e5e20abdaadf78fb83cc259281eb4cf80411c058c614
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-i/author
sha: 4346cfeeda48c35478e65ac259bfc09d0c5d05ab
tree: 4034be6836e93bdde0a79e1838789f149f58a2bf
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
index 173a52497..839c084ca 100644
--- a/voc-datalake/lambda/design_capture/capture_worker.py
+++ b/voc-datalake/lambda/design_capture/capture_worker.py
@@ -406,7 +406,7 @@ def run_capture(event: dict, deps: CaptureDeps) -> dict:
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

The three test files run on this break (1 of 131 red, this one); its section, red at its own assertion:

```
_ TestAWorkspacesWebsiteReference.test_a_workspace_that_is_not_active_is_never_captured _
voc-datalake/lambda/design_capture/test_design_capture_worker.py:507: in test_a_workspace_that_is_not_active_is_never_captured
    assert (result, sessions) == ({'status': 'skipped'}, [])
E   AssertionError: assert ({'status': 'ready'}, [120]) == ({'status': 'skipped'}, [])
E     
E     At index 0 diff: {'status': 'ready'} != {'status': 'skipped'}
E     Use -v to get more diff

FAILED voc-datalake/lambda/design_capture/test_design_capture_worker.py::TestAWorkspacesWebsiteReference::test_a_workspace_that_is_not_active_is_never_captured
======================== 1 failed, 130 passed in 16.24s ========================
```

## Green

Three runs of the command above after restoring the file (`cmp` equal to the evaluated copy), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/design_capture/test_design_capture_worker.py .       [100%]

============================== 1 passed in 0.45s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/design_capture/test_design_capture_worker.py .       [100%]

============================== 1 passed in 0.47s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/design_capture/test_design_capture_worker.py .       [100%]

============================== 1 passed in 0.47s ===============================
```

## Reasons

voc-design-capture's capture for a workspace that is not active opens no browser session and writes no object or row (the browser kit faked at its edge, the tables in moto). Red when the capture's check is dropped (and on D1).
