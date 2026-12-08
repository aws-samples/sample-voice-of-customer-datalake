---
item: 7.429.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_board.py::test_every_row_ballot_and_the_setup_move_to_defaults_board_as_they_are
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_board.py::test_every_row_ballot_and_the_setup_move_to_defaults_board_as_they_are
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

The recorded break replayed on this tree; the test red at its own assertion:

```
____ test_every_row_ballot_and_the_setup_move_to_defaults_board_as_they_are ____
voc-datalake/lambda/shared/test/test_migrate_copy_board.py:81: in test_every_row_ballot_and_the_setup_move_to_defaults_board_as_they_are
    copied(_run(script, deployment.store))
voc-datalake/lambda/shared/test/migrate_scripts.py:189: in copied
    _held((report['status'], report.get('outcome')) == ('ready', 'copied'), report)
voc-datalake/lambda/shared/test/migrate_scripts.py:196: in _held
    raise AssertionError(what)
E   AssertionError: {'status': 'refused', 'step': 'board', 'applied': True, 'checked_at': '2026-12-08T12:00:00.602299+00:00', 'dry_run': {'status': 'ready', 'refused': []}, 'workspace_id': 'ws_01M9ARCS1BASVNJAMP7D2S7P8Y', 'families': {'board': {'read': 0, 'copied': 0, 'already': 0, 'changed': 0}}, 'pages': 0, 'reason': 'unknown_board_row', 'family': 'board', 'operator': 'arn:aws:iam::111122223333:role/Operator', 'run_recorded': True}
---------------------------- Captured stdout setup -----------------------------
{"level":"INFO","location":"create_default:191","message":"Default created for the migration","timestamp":"2026-12-08 12:00:00,559+0000","service":"test-shared","workspace_id":"ws_01M9ARCS1BASVNJAMP7D2S7P8Y"}
------------------------------ Captured log setup ------------------------------
INFO     test-shared:platform_workspaces.py:191 Default created for the migration
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_board.py::test_every_row_ballot_and_the_setup_move_to_defaults_board_as_they_are
============================== 1 failed in 0.77s ===============================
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

============================== 1 passed in 0.79s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_board.py .             [100%]

============================== 1 passed in 0.80s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_board.py .             [100%]

============================== 1 passed in 0.85s ===============================
```

## Reasons

`test_every_row_ballot_and_the_setup_move_to_defaults_board_as_they_are`: as its name says. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (12 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's own commits (voc-eval3's 20:47 and 21:52 lines in voc-lead.md, 12-07) and run again here.
- **Re-recorded** by voc-eval3/1: train 26's frozen sha (296ec03c9): the entry moved with the train's edits to the copy engine, M1's families and the files its test reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
