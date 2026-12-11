---
item: 7.446.00
test: voc-datalake/lambda/api/test/test_feature_boards_workspace_keys.py::test_a_workspaces_rename_and_delete_touch_only_its_own_rows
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_feature_boards_workspace_keys.py::test_a_workspaces_rename_and_delete_touch_only_its_own_rows
```

## Break

In `voc-datalake/lambda/shared/feature_boards_store.py`, `old = {'Delete': {'TableName': table.name, 'Key': slug_key(str(board.get('slug', '')), workspace=workspace)}}` became `old = {'Delete': {'TableName': table.name, 'Key': slug_key(str(board.get('slug', '')), workspace=None)}}  # voc-eval3 break`. In my scratch tree at train 27's frozen sha (a38210c7d, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/feature_boards_store.py b/voc-datalake/lambda/shared/feature_boards_store.py
index a71a008f4..f1bc3c656 100644
--- a/voc-datalake/lambda/shared/feature_boards_store.py
+++ b/voc-datalake/lambda/shared/feature_boards_store.py
@@ -328,7 +328,7 @@ def _rename(table: Any, board: Mapping[str, Any], changes: Mapping[str, Any],
     update = {'Update': {'TableName': table.name, 'Key': board_key(board_id, workspace=workspace),
                          'UpdateExpression': f'SET {sets}', 'ConditionExpression': 'attribute_exists(pk)',
                          'ExpressionAttributeNames': names, 'ExpressionAttributeValues': {**values, ':now': now_iso()}}}
-    old = {'Delete': {'TableName': table.name, 'Key': slug_key(str(board.get('slug', '')), workspace=workspace)}}
+    old = {'Delete': {'TableName': table.name, 'Key': slug_key(str(board.get('slug', '')), workspace=None)}}  # voc-eval3 break
     guard = {**slug_key(new_slug, workspace=workspace), 'board_id': board_id}
     if not _transact(table, [_put(table, guard), old, update]):
         raise ConflictError(SLUG_TAKEN)
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_________ test_a_workspaces_rename_and_delete_touch_only_its_own_rows __________
voc-datalake/lambda/api/test/test_feature_boards_workspace_keys.py:111: in test_a_workspaces_rename_and_delete_touch_only_its_own_rows
    assert boards.find_board(table, 'beta', workspace=A) is None
E   AssertionError: assert {'pk': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#BOARD#brd_9315c53f', 'sk': 'META', 'board_id': 'brd_9315c53f', 'slug': 'beta-two', ...} is None
E    +  where {'pk': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#BOARD#brd_9315c53f', 'sk': 'META', 'board_id': 'brd_9315c53f', 'slug': 'beta-two', ...} = <function find_board at 0xfe8f198610c0>(dynamodb.Table(name='requests'), 'beta', workspace=WorkspaceScope(ws='ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'))
E    +    where <function find_board at 0xfe8f198610c0> = boards.find_board
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_feature_boards_workspace_keys.py::test_a_workspaces_rename_and_delete_touch_only_its_own_rows
============================== 1 failed in 0.69s ===============================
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

============================== 1 passed in 0.71s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_feature_boards_workspace_keys.py .     [100%]

============================== 1 passed in 0.70s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_feature_boards_workspace_keys.py .     [100%]

============================== 1 passed in 0.70s ===============================
```

## Reasons

`test_a_workspaces_rename_and_delete_touch_only_its_own_rows`: as its name says. Real path: the boards' stores (shared/feature_boards_store.py, feature_requests_store.py, feature_boards_limits.py) over moto's table and its listing index; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 00:55 and 04:3x (12-08) lines in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: train 36's frozen sha (ec9a1890a, nothing staged): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
