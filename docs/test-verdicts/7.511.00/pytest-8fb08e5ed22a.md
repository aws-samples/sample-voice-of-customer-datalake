---
item: 7.511.00
test: voc-datalake/lambda/api/test/test_feature_boards_workspace_audience.py::test_a_workspaces_boards_write_its_own_sign_up_row_and_never_the_deployments
digest: 9bdb9f07bba8a2a58a06d255812ba09627a12cc7013af190cc796e62c6bd75e7
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-g/author
sha: 688a5a0a4dc7564504f96338befcc35e1d51dfd1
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

The recorded break replayed on this tree; the test red at its own assertion:

```
_ test_a_workspaces_boards_write_its_own_sign_up_row_and_never_the_deployments _
voc-datalake/lambda/api/test/test_feature_boards_workspace_audience.py:49: in test_a_workspaces_boards_write_its_own_sign_up_row_and_never_the_deployments
    assert (_row(participants, A).get('anyone'), _row(participants, A).get('domains')) == (True, [])
E   assert (None, None) == (True, [])
E     
E     At index 0 diff: None != True
E     Use -v to get more diff
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_feature_boards_workspace_audience.py::test_a_workspaces_boards_write_its_own_sign_up_row_and_never_the_deployments
============================== 1 failed in 0.62s ===============================
```

## Green

Three runs after restoring (`cmp` equal), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_feature_boards_workspace_audience.py . [100%]

============================== 1 passed in 0.61s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_feature_boards_workspace_audience.py . [100%]

============================== 1 passed in 0.60s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_feature_boards_workspace_audience.py . [100%]

============================== 1 passed in 0.60s ===============================
```

## Reasons

`test_a_workspaces_boards_write_its_own_sign_up_row_and_never_the_deployments`: as its name says. Real path: the boards' store and access (shared/feature_boards_store.py, feature_boards_audience.py, feature_boards_access.py) saving real boards over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (3 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by another evaluator on the helper's own commit; these breaks are mine, written here on the carried code.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
