---
item: 7.429.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_board.py::test_a_verification_fixtures_board_row_refuses_the_step_as_the_projects_step_does[True-fixture0]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migrate_copy_board.py::test_a_verification_fixtures_board_row_refuses_the_step_as_the_projects_step_does[True-fixture0]'
```

## Break

In `voc-datalake/scripts/workspaces/migration_board.py`, `raise Refused(VERIFICATION_FIXTURE)` became `pass  # voc-eval3 break`. In my scratch tree at train 25's frozen sha (f260f3b6c, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_board.py b/voc-datalake/scripts/workspaces/migration_board.py
index 903086316..f1f5ccfe8 100644
--- a/voc-datalake/scripts/workspaces/migration_board.py
+++ b/voc-datalake/scripts/workspaces/migration_board.py
@@ -67,7 +67,7 @@
     if any(str(name).startswith('gsi') for name in item):
         raise Refused(INDEX_NOT_PLACED)
     if is_verification_fixture(item) or is_verification_fixture_project(item.get('project_id')):
-        raise Refused(VERIFICATION_FIXTURE)
+        pass  # voc-eval3 break
     sk = str(item[copier.MIGRATED_FROM]['sk'])
     if sk in (CONFIG_SK, LEGACY_SCORES_SK):
         return item
```

## Red

```
_ test_a_verification_fixtures_board_row_refuses_the_step_as_the_projects_step_does[True-fixture0] _
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_board.py:153: in test_a_verification_fixtures_board_row_refuses_the_step_as_the_projects_step_does
    assert (report['status'], report.get('reason')) == ('refused', 'verification_fixture_project'), report
E   AssertionError: {'status': 'refused', 'step': 'board', 'applied': True, 'checked_at': '2026-12-16T12:00:00.817772+00:00', ...}
E   assert ('refused', '...wn_board_row') == ('refused', '...ture_project')
E     
E     At index 1 diff: 'unknown_board_row' != 'verification_fixture_project'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_board.py::test_a_verification_fixtures_board_row_refuses_the_step_as_the_projects_step_does[True-fixture0]
============================== 1 failed in 0.91s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_board.py::test_a_verification_fixtures_board_row_refuses_the_step_as_the_projects_step_does[True-fixture0]
============================== 1 passed in 0.91s ===============================
```

```
============================== 1 passed in 1.10s ===============================
```

```
============================== 1 passed in 1.04s ===============================
```

## Reasons

`test_a_verification_fixtures_board_row_refuses_the_step_as_the_projects_step_does`: as its name says. This case: `True-fixture0`. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (4 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's own commits (voc-eval3's 20:47 and 21:52 lines in voc-lead.md, 12-07) and run again here.
- **Re-recorded** by voc-eval3/1: train 26's frozen sha (296ec03c9): the entry moved with the train's edits to the copy engine, M1's families and the files its test reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree 25d6973d at dd2bfd2a0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval3/1's; judged again on voc-lead's split of train 62's records (12-15 22:32), which gave voc-eval2 the entries train 62 alone moved.
