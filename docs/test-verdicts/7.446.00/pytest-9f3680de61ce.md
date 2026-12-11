---
item: 7.446.00
test: voc-datalake/lambda/api/test/test_feature_boards_workspace_keys.py::test_a_workspaces_boards_write_no_sign_up_row_the_deployments_do
digest: ee7cc8df71de8d249b89aa798bc587ac74e6649b0cf28fc3051e388bf3ea0af4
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

3h, the feedback boards' workspace form, B1 of 5 (voc-mp-g's design, voc-lead.md 21:15): the boards' store takes a workspace.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_feature_boards_workspace_keys.py::test_a_workspaces_boards_write_no_sign_up_row_the_deployments_do
```

## Break

(Refitted to the code as it is now, the same rule: the break's own line, on the code as train 31 left it (its context moved).) In `voc-datalake/lambda/shared/feature_boards_store.py`, `if workspace is None:` became `if True:  # voc-eval3 break`. In my scratch tree at train 27's frozen sha (a38210c7d, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/feature_boards_audience.py b/voc-datalake/lambda/shared/feature_boards_audience.py
index 1a51f1f2e..8952043dc 100644
--- a/voc-datalake/lambda/shared/feature_boards_audience.py
+++ b/voc-datalake/lambda/shared/feature_boards_audience.py
@@ -107,5 +107,5 @@ def derived_row(boards: Iterable[Mapping[str, Any]]) -> dict[str, Any]:
 def write_derived_row(participants: Any, row: Mapping[str, Any], *, workspace: WorkspaceScope | None) -> None:
     """The sign-up row of the deployment's boards, or of ``workspace``'s (its own ``WS#{ws}#SETTINGS`` /
     ``board_audience``, 7.511.00, D2), through the participants' layer's view of it, which refuses a key outside it."""
-    scoped_calls(participants, workspace).put_item(
-        Item={**board_audience_key(workspace=workspace), **row, 'updated_at': now_iso()})
+    scoped_calls(participants, None).put_item(  # voc-eval3 break: the deployment's row
+        Item={**board_audience_key(workspace=None), **row, 'updated_at': now_iso()})
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_______ test_a_workspaces_boards_write_no_sign_up_row_the_deployments_do _______
voc-datalake/lambda/api/test/test_feature_boards_workspace_keys.py:127: in test_a_workspaces_boards_write_no_sign_up_row_the_deployments_do
    assert 'Item' not in participants.get_item(Key=BOARD_AUDIENCE_KEY)
E   AssertionError: assert 'Item' not in {'Item': {'pk': 'SETTINGS', 'sk': 'board_audience', 'company': False, 'anyone': True, ...}, 'ResponseMetadata': {'Requ...i, 11 Dec 2026 12:00:00 GMT', 'content-type': 'application/x-amz-json-1.0', 'status': '200', ...}, 'RetryAttempts': 0}}
E    +  where {'Item': {'pk': 'SETTINGS', 'sk': 'board_audience', 'company': False, 'anyone': True, ...}, 'ResponseMetadata': {'Requ...i, 11 Dec 2026 12:00:00 GMT', 'content-type': 'application/x-amz-json-1.0', 'status': '200', ...}, 'RetryAttempts': 0}} = get_item(Key={'pk': 'SETTINGS', 'sk': 'board_audience'})
E    +    where get_item = dynamodb.Table(name='participants').get_item
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_feature_boards_workspace_keys.py::test_a_workspaces_boards_write_no_sign_up_row_the_deployments_do
============================== 1 failed in 0.65s ===============================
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

voc-datalake/lambda/api/test/test_feature_boards_workspace_keys.py .     [100%]

============================== 1 passed in 0.61s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_feature_boards_workspace_keys.py .     [100%]

============================== 1 passed in 0.60s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_feature_boards_workspace_keys.py .     [100%]

============================== 1 passed in 0.63s ===============================
```

## Reasons

The sign-up row (voc-participants ``SETTINGS``/``board_audience``) is the deployment's: a workspace's board writes none until its own form is built, so the board pool admits no one by it meanwhile (fail closed). Real path: the boards' stores (shared/feature_boards_store.py, feature_requests_store.py, feature_boards_limits.py) over moto's table and its listing index; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 00:55 and 04:3x (12-08) lines in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: train 36's frozen sha (ec9a1890a, nothing staged): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
