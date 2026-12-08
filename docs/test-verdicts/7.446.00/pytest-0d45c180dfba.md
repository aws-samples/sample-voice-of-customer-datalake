---
item: 7.446.00
test: voc-datalake/lambda/api/test/test_feature_boards_workspace_keys.py::test_a_sign_up_row_past_its_limits_refuses_before_any_board_is_written[workspace]
digest: 006403bf4b390c35f8d4956a14796e94e74ebca7d729ee8e62d07956c61e95cf
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-g/author
sha: a38210c7d30065b31094f17136ad139c8763f80a
tree: 65a450f7e79e2d810e0b20d1324c45a7c86c52a4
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_feature_boards_workspace_keys.py::test_a_sign_up_row_past_its_limits_refuses_before_any_board_is_written[workspace]'
```

## Break

In `voc-datalake/lambda/shared/feature_boards_store.py`, `row = _audience_row(_with(boards, board, board_id))` became `row = _audience_row(_with(boards, board, board_id))  # voc-eval3 break: derived after the write`. In my scratch tree at train 27's frozen sha (a38210c7d, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/feature_boards_store.py b/voc-datalake/lambda/shared/feature_boards_store.py
index a71a008f4..e2a407496 100644
--- a/voc-datalake/lambda/shared/feature_boards_store.py
+++ b/voc-datalake/lambda/shared/feature_boards_store.py
@@ -278,10 +278,10 @@ def create_board(table: Any, participants: Any, values: Mapping[str, Any], creat
     if not explicit and find_board(table, slug, workspace=workspace) is not None:
         slug = f'{slug[:MAX_SLUG - _SLUG_SUFFIX]}-{suffix}'
     board = _new_board(board_id, slug, values, created_by, workspace)
-    row = _audience_row(_with(boards, board, board_id))
     guard = {**slug_key(slug, workspace=workspace), 'board_id': board_id}
     if not _transact(table, [_put(table, board), _put(table, guard)]):
         raise ConflictError(SLUG_TAKEN)
+    row = _audience_row(_with(boards, board, board_id))  # voc-eval3 break: derived after the write
     _refresh_audience(participants, row, workspace)
     return board
 
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_ test_a_sign_up_row_past_its_limits_refuses_before_any_board_is_written[workspace] _
voc-datalake/lambda/api/test/test_feature_boards_workspace_keys.py:191: in test_a_sign_up_row_past_its_limits_refuses_before_any_board_is_written
    assert _pks(table) == before
E   AssertionError: assert {'WS#ws_01JC3...8#SLUG#gamma'} == {'WS#ws_01JC3...D8#SLUG#beta'}
E     
E     Extra items in the left set:
E     'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#SLUG#gamma'
E     'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#BOARD#brd_1f8bfcbf'
E     Use -v to get more diff

FAILED voc-datalake/lambda/api/test/test_feature_boards_workspace_keys.py::test_a_sign_up_row_past_its_limits_refuses_before_any_board_is_written[workspace]
========================= 2 failed, 8 passed in 2.96s ==========================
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

voc-datalake/lambda/api/test/test_feature_boards_workspace_keys.py .     [100%]

============================== 1 passed in 0.79s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_feature_boards_workspace_keys.py .     [100%]

============================== 1 passed in 0.80s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_feature_boards_workspace_keys.py .     [100%]

============================== 1 passed in 0.77s ===============================
```

## Reasons

The boards' sign-up row is derived (and its union limits checked: a 400) before a create or an edit writes, in every scope, so a refused save leaves nothing written. This case: `workspace`. Real path: the boards' stores (shared/feature_boards_store.py, feature_requests_store.py, feature_boards_limits.py) over moto's table and its listing index; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 00:55 and 04:3x (12-08) lines in voc-lead.md) and run again here.
