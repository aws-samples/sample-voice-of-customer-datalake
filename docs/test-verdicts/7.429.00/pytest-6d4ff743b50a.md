---
item: 7.429.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_board.py::test_every_row_ballot_and_the_setup_move_to_defaults_board_as_they_are
digest: 47701b5aa62df4182e0ea50eee22106d0fed04db7adc75f25cd0afcb43b4ec19
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-c/author
sha: dd2bfd2a0
tree: 25d6973d9e1b3ac29043c2697a8645dc1185b541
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
@@ -69,7 +69,9 @@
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

```
____ test_every_row_ballot_and_the_setup_move_to_defaults_board_as_they_are ____
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_board.py:83: in test_every_row_ballot_and_the_setup_move_to_defaults_board_as_they_are
    assert set(copies) == {(f'WS#{deployment.ws}#{BOARD}', row['sk']) for row in ROWS}
E   AssertionError: assert {('WS#ws_01M9...ORES#legacy')} == {('WS#ws_01M9...N', 'SCORES')}
E     
E     Extra items in the left set:
E     ('WS#ws_01M9ZBJH444QQC2G1ZCN7ZYY7Z#PRIORITIZATION', 'SCORES#legacy')
E     Extra items in the right set:
E     ('WS#ws_01M9ZBJH444QQC2G1ZCN7ZYY7Z#PRIORITIZATION', 'SCORES')
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_board.py::test_every_row_ballot_and_the_setup_move_to_defaults_board_as_they_are
============================== 1 failed in 0.90s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_board.py::test_every_row_ballot_and_the_setup_move_to_defaults_board_as_they_are
============================== 1 passed in 1.07s ===============================
```

```
============================== 1 passed in 1.09s ===============================
```

```
============================== 1 passed in 1.11s ===============================
```

## Reasons

`test_every_row_ballot_and_the_setup_move_to_defaults_board_as_they_are`: as its name says. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (12 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's own commits (voc-eval3's 20:47 and 21:52 lines in voc-lead.md, 12-07) and run again here.
- **Re-recorded** by voc-eval3/1: train 26's frozen sha (296ec03c9): the entry moved with the train's edits to the copy engine, M1's families and the files its test reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): the replayed Break crashed before the test's own assertion (voc-lead 07:46); the test unchanged, its Break refitted by hand to the same rule, red at its own assertion, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree 25d6973d at dd2bfd2a0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval3/1's; judged again on voc-lead's split of train 62's records (12-15 22:32), which gave voc-eval2 the entries train 62 alone moved.
