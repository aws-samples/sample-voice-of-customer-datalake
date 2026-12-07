---
item: 7.429.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_board.py::test_a_row_form_the_board_does_not_have_refuses_the_step_before_any_write[True-OTHER-unknown_board_row]
digest: bd06854f98b4a9165c1e37769528f2a9b99bc6f720f1032e32a0aad76731e5cc
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-c/author
sha: f260f3b6c263efdb50dd476d1c767639204ccf8d
tree: cca153431ac931ec58d47cdef2107e3df106acd8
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

The test file run on this break; its section, red at its own assertion:

```
_ test_a_row_form_the_board_does_not_have_refuses_the_step_before_any_write[True-OTHER-unknown_board_row] _
voc-datalake/lambda/shared/test/test_migrate_copy_board.py:130: in test_a_row_form_the_board_does_not_have_refuses_the_step_before_any_write
    assert (report['status'], report.get('reason'), report.get('family')) == ('refused', reason, 'board'), report
E   AssertionError: {'status': 'ready', 'step': 'board', 'applied': True, 'checked_at': '2026-12-07T12:00:18.080128+00:00', ...}
E   assert ('ready', None, None) == ('refused', '...row', 'board')
E     
E     At index 0 diff: 'ready' != 'refused'
E     Use -v to get more diff

FAILED voc-datalake/lambda/shared/test/test_migrate_copy_board.py::test_a_row_form_the_board_does_not_have_refuses_the_step_before_any_write[True-OTHER-unknown_board_row]
======================== 2 failed, 451 passed in 23.66s ========================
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

voc-datalake/lambda/shared/test/test_migrate_copy_board.py .             [100%]

============================== 1 passed in 0.72s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_board.py .             [100%]

============================== 1 passed in 0.67s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_board.py .             [100%]

============================== 1 passed in 0.65s ===============================
```

## Reasons

`test_a_row_form_the_board_does_not_have_refuses_the_step_before_any_write`: as its name says. This case: `True-OTHER-unknown_board_row`. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's own commits (voc-eval3's 20:47 and 21:52 lines in voc-lead.md, 12-07) and run again here.
