---
item: 7.429.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_board.py::test_a_rerun_writes_nothing_twice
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_board.py::test_a_rerun_writes_nothing_twice
```

## Break

In `voc-datalake/scripts/workspaces/migration_board.py`, `if sk in (CONFIG_SK, LEGACY_SCORES_SK):` became `if sk in (CONFIG_SK,):  # voc-eval3 break: SCORES no longer a board row`. In my scratch tree at train 25's frozen sha (f260f3b6c, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_board.py b/voc-datalake/scripts/workspaces/migration_board.py
index 903086316..1c3067c12 100644
--- a/voc-datalake/scripts/workspaces/migration_board.py
+++ b/voc-datalake/scripts/workspaces/migration_board.py
@@ -69,7 +69,7 @@ def board_item(item: dict[str, Any]) -> dict[str, Any]:
     if is_verification_fixture(item) or is_verification_fixture_project(item.get('project_id')):
         raise Refused(VERIFICATION_FIXTURE)
     sk = str(item[copier.MIGRATED_FROM]['sk'])
-    if sk in (CONFIG_SK, LEGACY_SCORES_SK):
+    if sk in (CONFIG_SK,):  # voc-eval3 break: SCORES no longer a board row
         return item
     if sk.startswith(ROW_SK_PREFIX):
         row_id = sk.removeprefix(ROW_SK_PREFIX)
```

## Red

The test file run on this break; its section, red at its own assertion:

```
______________________ test_a_rerun_writes_nothing_twice _______________________
voc-datalake/lambda/shared/test/test_migrate_copy_board.py:97: in test_a_rerun_writes_nothing_twice
    assert (families['board']['copied'], families['board']['already']) == (0, len(ROWS))
E   assert (0, 0) == (0, 5)
E     
E     At index 1 diff: 0 != 5
E     Use -v to get more diff

FAILED voc-datalake/lambda/shared/test/test_migrate_copy_board.py::test_a_rerun_writes_nothing_twice
======================= 12 failed, 441 passed in 23.96s ========================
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

============================== 1 passed in 0.75s ===============================
```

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

============================== 1 passed in 0.71s ===============================
```

## Reasons

`test_a_rerun_writes_nothing_twice`: as its name says. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (12 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's own commits (voc-eval3's 20:47 and 21:52 lines in voc-lead.md, 12-07) and run again here.
