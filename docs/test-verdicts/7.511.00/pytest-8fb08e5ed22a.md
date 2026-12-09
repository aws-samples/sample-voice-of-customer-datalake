---
item: 7.511.00
test: voc-datalake/lambda/api/test/test_feature_boards_workspace_audience.py::test_a_workspaces_boards_write_its_own_sign_up_row_and_never_the_deployments
digest: bbc8e5c35c9de5519cd716a49f1a3936a634007e0d647490d93d01b83be97cee
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-g/author
sha: ec9a1890a73410f660affbd716c5bc69e4248fd2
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

3h, the feedback boards' workspace form, B3a (voc-mp-g's B3 design, ~/reports/voc-mp-g-b3-design.md; D2; on 7.508.00): a workspace's boards keep their own sign-up audience.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_feature_boards_workspace_audience.py::test_a_workspaces_boards_write_its_own_sign_up_row_and_never_the_deployments
```

## Break

In `voc-datalake/lambda/shared/feature_boards_audience.py`, `scoped_calls(participants, workspace).put_item(; Item={**board_audience_key(workspace=workspace), **row, 'updated_at': now_iso()})` became `scoped_calls(participants, None).put_item(  # voc-eval3 break; Item={**board_audience_key(workspace=None), **row, 'updated_at': now_iso()})`. In my scratch tree at train 36's frozen sha (ec9a1890a, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/feature_boards_audience.py b/voc-datalake/lambda/shared/feature_boards_audience.py
--- a/voc-datalake/lambda/shared/feature_boards_audience.py
+++ b/voc-datalake/lambda/shared/feature_boards_audience.py
@@ -107,5 +107,5 @@
 def write_derived_row(participants: Any, row: Mapping[str, Any], *, workspace: WorkspaceScope | None) -> None:
     """The sign-up row of the deployment's boards, or of ``workspace``'s (its own ``WS#{ws}#SETTINGS`` /
     ``board_audience``, 7.511.00, D2), through the participants' layer's view of it, which refuses a key outside it."""
-    scoped_calls(participants, workspace).put_item(
-        Item={**board_audience_key(workspace=workspace), **row, 'updated_at': now_iso()})
+    scoped_calls(participants, None).put_item(  # voc-eval3 break
+        Item={**board_audience_key(workspace=None), **row, 'updated_at': now_iso()})
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_ test_a_workspaces_boards_write_its_own_sign_up_row_and_never_the_deployments _
voc-datalake/lambda/api/test/test_feature_boards_workspace_audience.py:49: in test_a_workspaces_boards_write_its_own_sign_up_row_and_never_the_deployments
    assert (_row(participants, A).get('anyone'), _row(participants, A).get('domains')) == (True, [])
E   assert (None, None) == (True, [])
E     
E     At index 0 diff: None != True
E     Use -v to get more diff

FAILED voc-datalake/lambda/api/test/test_feature_boards_workspace_audience.py::test_a_workspaces_boards_write_its_own_sign_up_row_and_never_the_deployments
========================= 3 failed, 2 passed in 1.07s ==========================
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

voc-datalake/lambda/api/test/test_feature_boards_workspace_audience.py . [100%]

============================== 1 passed in 0.66s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_feature_boards_workspace_audience.py . [100%]

============================== 1 passed in 0.66s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_feature_boards_workspace_audience.py . [100%]

============================== 1 passed in 0.67s ===============================
```

## Reasons

`test_a_workspaces_boards_write_its_own_sign_up_row_and_never_the_deployments`: as its name says. Real path: the boards' store and access (shared/feature_boards_store.py, feature_boards_audience.py, feature_boards_access.py) saving real boards over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (3 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by another evaluator on the helper's own commit; these breaks are mine, written here on the carried code.
