---
item: 7.535.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_feature_boards.py::test_a_listed_board_with_no_copy_yet_is_left_out_and_named
digest: bef241ed858073dbab282b8e4862d6c50499f7feddbebdc98870ffbec7493a23
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-g/author
sha: 6e618332404fe6075bbf1cbcaf2d8f9117084e8f
tree: 789524e2c5e9696aa921bf2064c0fa79ab2568e9
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The feedback boards' migration follow-up (on 7.520.00): a supporter erased between M2 and M3 counts once in default, and the audience rebuild no longer refuses into…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_feature_boards.py::test_a_listed_board_with_no_copy_yet_is_left_out_and_named
```

## Break

In `voc-datalake/scripts/workspaces/migration_feature_boards.py`, `missing.append(board_id)` became `pass  # voc-eval3 break`. In my scratch tree at train 39's freeze (b00a9ee68) with voc-lead's landing fix staged (tree 529f652d), overlaid and checked byte for byte; restored and checked after.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_feature_boards.py b/voc-datalake/scripts/workspaces/migration_feature_boards.py
--- a/voc-datalake/scripts/workspaces/migration_feature_boards.py
+++ b/voc-datalake/scripts/workspaces/migration_feature_boards.py
@@ -285,7 +285,7 @@
     for board_id in ids:
         copy = read_copy(board_id)
         if copy is None:
-            missing.append(board_id)
+            pass  # voc-eval3 break
         else:
             boards.append(copy)
     row = audience_row(boards)
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
__________ test_a_listed_board_with_no_copy_yet_is_left_out_and_named __________
voc-datalake/lambda/shared/test/test_migrate_copy_feature_boards.py:426: in test_a_listed_board_with_no_copy_yet_is_left_out_and_named
    assert (report['board_audience'], report['boards_without_copy']) == ('rebuilt', [OPEN]), report
E   AssertionError: {'status': 'ready', 'step': 'feature-boards', 'applied': True, 'checked_at': '2026-12-11T12:00:00.723479+00:00', ...}
E   assert ('rebuilt', []) == ('rebuilt', ['brd_9c8d7e6f'])
E     
E     At index 1 diff: [] != ['brd_9c8d7e6f']
E     Use -v to get more diff
---------------------------- Captured stdout setup -----------------------------
{"level":"INFO","location":"create_default:195","message":"Default created for the migration","timestamp":"2026-12-11 12:00:00,623+0000","service":"test-shared","workspace_id":"ws_01M9JFJY3B9J3Q2KG6ZV8P8M16"}
------------------------------ Captured log setup ------------------------------
INFO     test-shared:platform_workspaces.py:195 Default created for the migration
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_feature_boards.py::test_a_listed_board_with_no_copy_yet_is_left_out_and_named
============================== 1 failed in 0.84s ===============================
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

voc-datalake/lambda/shared/test/test_migrate_copy_feature_boards.py .    [100%]

============================== 1 passed in 0.84s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_feature_boards.py .    [100%]

============================== 1 passed in 0.86s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_feature_boards.py .    [100%]

============================== 1 passed in 0.89s ===============================
```

## Reasons

A board the deployment lists whose copy default does not hold yet (made after the walk, here between a stopped rebuild and its rerun, whose walk is done and never walks again): left out of the row, which is still written from the others (it can only narrow who may sign up), and named in the report (``boards_without_copy``); never a refusal, which no rerun could clear. M3's delta copies it and rebuilds the row with it. Real path: voc-retention's erasure job (jobs/retention/boards.py, boards_rekey.py, runs.py, handler.py) through its handler over moto's tables, and M2's and M3's feature-boards step (scripts/workspaces/migrate_copy.py) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by me on voc-mp-g's patches (voc-lead.md 04:4x), re-judged here on voc-lead's carry fixes (a +1's tombstone create-only, every terminal write dropping the secret).
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 48's freeze (6e6183324): its rewrites moved the entry's digest; replayed once at the sha, its own Break, red at its own assertion. The Break above is the recorded one, replayed; the Red and Green above are this run's.
