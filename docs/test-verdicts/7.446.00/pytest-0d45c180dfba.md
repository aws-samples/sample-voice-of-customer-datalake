---
item: 7.446.00
test: voc-datalake/lambda/api/test/test_feature_boards_workspace_keys.py::test_a_sign_up_row_past_its_limits_refuses_before_any_board_is_written[workspace]
digest: 52cd52658f41fa6e172a14d16e1c0b49417824ca2457da26f00d8578e6888ea8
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

3h, the feedback boards' workspace form, B1 of 5 (voc-mp-g's design, voc-lead.md 21:15): the boards' store takes a workspace.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_feature_boards_workspace_keys.py::test_a_sign_up_row_past_its_limits_refuses_before_any_board_is_written[workspace]'
```

## Break

(Refitted to the code as it is now, the same rule: the break's own changed lines alone, on the code as this train left it (only their context moved).) In `voc-datalake/lambda/shared/feature_boards_store.py`, `row = _audience_row(_with(boards, board, board_id))` became `row = _audience_row(_with(boards, board, board_id))  # voc-eval3 break: derived after the write`. In my scratch tree at train 27's frozen sha (a38210c7d, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/feature_boards_store.py b/voc-datalake/lambda/shared/feature_boards_store.py
index fb4ae023e..01fc79d53 100644
--- a/voc-datalake/lambda/shared/feature_boards_store.py
+++ b/voc-datalake/lambda/shared/feature_boards_store.py
@@ -273,10 +273,10 @@ def create_board(table: Any, participants: Any, values: Mapping[str, Any], creat
     if not explicit and find_board(table, slug, workspace=workspace) is not None:
         slug = f'{slug[:MAX_SLUG - _SLUG_SUFFIX]}-{suffix}'
     board = _new_board(board_id, slug, values, created_by, workspace)
-    row = _audience_row(_with(boards, board, board_id))
     guard = {**slug_key(slug, workspace=workspace), 'board_id': board_id}
     if not _transact(table, [_put(table, board), _put(table, guard)]):
         raise ConflictError(SLUG_TAKEN)
+    row = _audience_row(_with(boards, board, board_id))  # voc-eval3 break: derived after the write
     write_derived_row(participants, row, workspace=workspace)
     return board
 
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_ test_a_sign_up_row_past_its_limits_refuses_before_any_board_is_written[workspace] _
voc-datalake/lambda/api/test/test_feature_boards_workspace_keys.py:192: in test_a_sign_up_row_past_its_limits_refuses_before_any_board_is_written
    assert _pks(table) == before
E   AssertionError: assert {'WS#ws_01JC3...8#SLUG#gamma'} == {'WS#ws_01JC3...D8#SLUG#beta'}
E     
E     Extra items in the left set:
E     'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#BOARD#brd_5683e620'
E     'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#SLUG#gamma'
E     Use -v to get more diff
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_feature_boards_workspace_keys.py::test_a_sign_up_row_past_its_limits_refuses_before_any_board_is_written[workspace]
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

============================== 1 passed in 0.61s ===============================
```

## Reasons

The boards' sign-up row is derived (and its union limits checked: a 400) before a create or an edit writes, in every scope, so a refused save leaves nothing written. This case: `workspace`. Real path: the boards' stores (shared/feature_boards_store.py, feature_requests_store.py, feature_boards_limits.py) over moto's table and its listing index; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 00:55 and 04:3x (12-08) lines in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: train 36's frozen sha (ec9a1890a, nothing staged): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
