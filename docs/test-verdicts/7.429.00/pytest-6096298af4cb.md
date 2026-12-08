---
item: 7.429.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_board.py::test_a_row_form_the_board_does_not_have_refuses_the_step_before_any_write[True-OTHER-unknown_board_row]
digest: 2be6946a0421564013038f10a0c8d18a01c857c51a18080af24e4606e85b9162
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-c/author
sha: 296ec03c9d7ac5845da076f26c9b5b21cc3de85a
tree: 61b26226a97ab64bf130423aa71082431de16b50
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M2's copy of the deployment's prioritization board into default: its rows, ballots, scoring setup and legacy scores.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migrate_copy_board.py::test_a_row_form_the_board_does_not_have_refuses_the_step_before_any_write[True-OTHER-unknown_board_row]'
```

## Break

In `voc-datalake/scripts/workspaces/migration_board.py`, `raise Refused(UNKNOWN_BOARD_ROW)` became `return item  # voc-eval3 break`. In my scratch tree at train 25's frozen sha (f260f3b6c, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_board.py b/voc-datalake/scripts/workspaces/migration_board.py
index 903086316..60d757b1a 100644
--- a/voc-datalake/scripts/workspaces/migration_board.py
+++ b/voc-datalake/scripts/workspaces/migration_board.py
@@ -82,7 +82,7 @@ def board_item(item: dict[str, Any]) -> dict[str, Any]:
                 or parsed[1] in REVIEWER_KINDS):
             raise Refused(MALFORMED_BALLOT)
         return item
-    raise Refused(UNKNOWN_BOARD_ROW)
+    return item  # voc-eval3 break
 
 
 def projects_held(claim_of: Callable[[str], str | None], ws: str,
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_ test_a_row_form_the_board_does_not_have_refuses_the_step_before_any_write[True-OTHER-unknown_board_row] _
voc-datalake/lambda/shared/test/test_migrate_copy_board.py:130: in test_a_row_form_the_board_does_not_have_refuses_the_step_before_any_write
    assert (report['status'], report.get('reason'), report.get('family')) == ('refused', reason, 'board'), report
E   AssertionError: {'status': 'ready', 'step': 'board', 'applied': True, 'checked_at': '2026-12-08T12:00:01.498759+00:00', ...}
E   assert ('ready', None, None) == ('refused', '...row', 'board')
E     
E     At index 0 diff: 'ready' != 'refused'
E     Use -v to get more diff
---------------------------- Captured stdout setup -----------------------------
{"level":"INFO","location":"create_default:191","message":"Default created for the migration","timestamp":"2026-12-08 12:00:01,351+0000","service":"test-shared","workspace_id":"ws_01M9ARCSSZCN6HS5N5HAH8KY1D"}
------------------------------ Captured log setup ------------------------------
INFO     test-shared:platform_workspaces.py:191 Default created for the migration
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_board.py::test_a_row_form_the_board_does_not_have_refuses_the_step_before_any_write[True-OTHER-unknown_board_row]
============================== 1 failed in 1.91s ===============================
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

voc-datalake/lambda/shared/test/test_migrate_copy_board.py .             [100%]

============================== 1 passed in 1.39s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_board.py .             [100%]

============================== 1 passed in 2.28s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_board.py .             [100%]

============================== 1 passed in 3.65s ===============================
```

## Reasons

`test_a_row_form_the_board_does_not_have_refuses_the_step_before_any_write`: as its name says. This case: `True-OTHER-unknown_board_row`. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's own commits (voc-eval3's 20:47 and 21:52 lines in voc-lead.md, 12-07) and run again here.
- **Re-recorded** by voc-eval3/1: train 26's frozen sha (296ec03c9): the entry moved with the train's edits to the copy engine, M1's families and the files its test reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
