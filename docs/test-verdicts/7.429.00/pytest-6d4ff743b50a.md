---
item: 7.429.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_board.py::test_every_row_ballot_and_the_setup_move_to_defaults_board_as_they_are
digest: f9ee56fe66866e9f10791c5b63674dda7d71ed671915c3009c3a021c4d36997b
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-c/author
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

3h-M2's copy of the deployment's prioritization board into default: its rows, ballots, scoring setup and legacy scores.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_board.py::test_every_row_ballot_and_the_setup_move_to_defaults_board_as_they_are
```

## Break

(Refitted to the code as it is now, the same rule: The legacy scores row (SCORES) no longer moves to default's board as it is: it is copied under another sort key (SCORES#legacy), so default's board holds no SCORES row, while the step stays ready and copied.) In `voc-datalake/scripts/workspaces/migration_board.py`, `if sk in (CONFIG_SK, LEGACY_SCORES_SK):` became `if sk in (CONFIG_SK,):  # voc-eval3 break: SCORES no longer a board row`. In my scratch tree at train 25's frozen sha (f260f3b6c, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_board.py b/voc-datalake/scripts/workspaces/migration_board.py
index 903086316..a75bdb685 100644
--- a/voc-datalake/scripts/workspaces/migration_board.py
+++ b/voc-datalake/scripts/workspaces/migration_board.py
@@ -69,7 +69,9 @@ def board_item(item: dict[str, Any]) -> dict[str, Any]:
     if is_verification_fixture(item) or is_verification_fixture_project(item.get('project_id')):
         raise Refused(VERIFICATION_FIXTURE)
     sk = str(item[copier.MIGRATED_FROM]['sk'])
-    if sk in (CONFIG_SK, LEGACY_SCORES_SK):
+    if sk == LEGACY_SCORES_SK:  # voc-eval3 break
+        return {**item, 'sk': f'{LEGACY_SCORES_SK}#legacy'}  # voc-eval3 break
+    if sk in (CONFIG_SK,):  # voc-eval3 break
         return item
     if sk.startswith(ROW_SK_PREFIX):
         row_id = sk.removeprefix(ROW_SK_PREFIX)
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
____ test_every_row_ballot_and_the_setup_move_to_defaults_board_as_they_are ____
voc-datalake/lambda/shared/test/test_migrate_copy_board.py:83: in test_every_row_ballot_and_the_setup_move_to_defaults_board_as_they_are
    assert set(copies) == {(f'WS#{deployment.ws}#{BOARD}', row['sk']) for row in ROWS}
E   AssertionError: assert {('WS#ws_01M9...ORES#legacy')} == {('WS#ws_01M9...N', 'SCORES')}
E     
E     Extra items in the left set:
E     ('WS#ws_01M9JFJXZZ3PVJFX4MVYVM0CDA#PRIORITIZATION', 'SCORES#legacy')
E     Extra items in the right set:
E     ('WS#ws_01M9JFJXZZ3PVJFX4MVYVM0CDA#PRIORITIZATION', 'SCORES')
E     Use -v to get more diff
---------------------------- Captured stdout setup -----------------------------
{"level":"INFO","location":"create_default:195","message":"Default created for the migration","timestamp":"2026-12-11 12:00:00,514+0000","service":"test-shared","workspace_id":"ws_01M9JFJXZZ3PVJFX4MVYVM0CDA"}
------------------------------ Captured log setup ------------------------------
INFO     test-shared:platform_workspaces.py:195 Default created for the migration
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_board.py::test_every_row_ballot_and_the_setup_move_to_defaults_board_as_they_are
============================== 1 failed in 0.71s ===============================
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

============================== 1 passed in 0.76s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_board.py .             [100%]

============================== 1 passed in 0.78s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_board.py .             [100%]

============================== 1 passed in 0.82s ===============================
```

## Reasons

`test_every_row_ballot_and_the_setup_move_to_defaults_board_as_they_are`: as its name says. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (12 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's own commits (voc-eval3's 20:47 and 21:52 lines in voc-lead.md, 12-07) and run again here.
- **Re-recorded** by voc-eval3/1: train 26's frozen sha (296ec03c9): the entry moved with the train's edits to the copy engine, M1's families and the files its test reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): the replayed Break crashed before the test's own assertion (voc-lead 07:46); the test unchanged, its Break refitted by hand to the same rule, red at its own assertion, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
