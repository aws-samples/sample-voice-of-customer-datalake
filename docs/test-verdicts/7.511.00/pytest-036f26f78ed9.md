---
item: 7.511.00
test: voc-datalake/lambda/api/test/test_feature_boards_workspace_audience.py::test_archiving_a_workspaces_only_open_board_takes_it_out_of_its_row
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_feature_boards_workspace_audience.py::test_archiving_a_workspaces_only_open_board_takes_it_out_of_its_row
```

## Break

In `voc-datalake/lambda/shared/feature_boards_store.py`, `write_derived_row(participants, row, workspace=workspace); return updated` became `return updated  # voc-eval3 break`. In my scratch tree at train 36's frozen sha (ec9a1890a, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/feature_boards_store.py b/voc-datalake/lambda/shared/feature_boards_store.py
--- a/voc-datalake/lambda/shared/feature_boards_store.py
+++ b/voc-datalake/lambda/shared/feature_boards_store.py
@@ -343,8 +343,7 @@
         updated = _rename(table, board, changes, workspace)
     else:
         updated = update_existing(table, board_key(board_id, workspace=workspace), changes, BOARD_NOT_FOUND)
-    write_derived_row(participants, row, workspace=workspace)
-    return updated
+    return updated  # voc-eval3 break
 
 
 def delete_board(table: Any, participants: Any, board: Mapping[str, Any], *,
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_____ test_archiving_a_workspaces_only_open_board_takes_it_out_of_its_row ______
voc-datalake/lambda/api/test/test_feature_boards_workspace_audience.py:61: in test_archiving_a_workspaces_only_open_board_takes_it_out_of_its_row
    assert _row(participants, A).get('anyone') is False
E   AssertionError: assert True is False
E    +  where True = <built-in method get of dict object at 0xfa823fd4b4c0>('anyone')
E    +    where <built-in method get of dict object at 0xfa823fd4b4c0> = {'pk': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#SETTINGS', 'sk': 'board_audience', 'company': False, 'anyone': True, ...}.get
E    +      where {'pk': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#SETTINGS', 'sk': 'board_audience', 'company': False, 'anyone': True, ...} = _row(dynamodb.Table(name='participants'), WorkspaceScope(ws='ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'))
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_feature_boards_workspace_audience.py::test_archiving_a_workspaces_only_open_board_takes_it_out_of_its_row
============================== 1 failed in 0.63s ===============================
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

============================== 1 passed in 0.59s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_feature_boards_workspace_audience.py . [100%]

============================== 1 passed in 0.59s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_feature_boards_workspace_audience.py . [100%]

============================== 1 passed in 0.59s ===============================
```

## Reasons

`test_archiving_a_workspaces_only_open_board_takes_it_out_of_its_row`: as its name says. Real path: the boards' store and access (shared/feature_boards_store.py, feature_boards_audience.py, feature_boards_access.py) saving real boards over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by another evaluator on the helper's own commit; these breaks are mine, written here on the carried code.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
