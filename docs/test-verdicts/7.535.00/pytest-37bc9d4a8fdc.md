---
item: 7.535.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_feature_boards.py::test_a_walk_that_copied_every_listed_board_names_none_left_out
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_feature_boards.py::test_a_walk_that_copied_every_listed_board_names_none_left_out
```

## Break

(Refitted to the code as it is now, the same rule: The rebuild's report no longer names exactly the listed boards left out: every listed board with a copy in default is named in boards_without_copy too, so a walk that copied every board names them all as left out.) In `voc-datalake/scripts/workspaces/migrate_copy.py`, `return {**result, 'board_audience': done, BOARDS_WITHOUT_COPY: missing, **lock.shown()}` became `return {**result, 'board_audience': done, **lock.shown()}  # voc-eval3 break`. In my scratch tree at train 39's freeze (b00a9ee68) with voc-lead's landing fix staged (tree 529f652d), overlaid and checked byte for byte; restored and checked after.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_feature_boards.py b/voc-datalake/scripts/workspaces/migration_feature_boards.py
index 848bf353d..dab0db6aa 100644
--- a/voc-datalake/scripts/workspaces/migration_feature_boards.py
+++ b/voc-datalake/scripts/workspaces/migration_feature_boards.py
@@ -287,6 +287,7 @@ def rebuild_audience(ids: Sequence[str], read_copy: Callable[[str], Mapping[str,
             missing.append(board_id)
         else:
             boards.append(copy)
+            missing.append(board_id)  # voc-eval3 break
     row = audience_row(boards)
     if there is not None and {name: there.get(name) for name in AUDIENCE_FIELDS} == row:
         return UNCHANGED, missing
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
________ test_a_walk_that_copied_every_listed_board_names_none_left_out ________
voc-datalake/lambda/shared/test/test_migrate_copy_feature_boards.py:465: in test_a_walk_that_copied_every_listed_board_names_none_left_out
    assert (report['board_audience'], report['boards_without_copy']) == ('rebuilt', [])
E   AssertionError: assert ('rebuilt', [... 'brd_sales']) == ('rebuilt', [])
E     
E     At index 1 diff: ['brd_0a1b2c3d', 'brd_5e6f7a8b', 'brd_sales'] != []
E     Use -v to get more diff
---------------------------- Captured stdout setup -----------------------------
{"level":"INFO","location":"create_default:195","message":"Default created for the migration","timestamp":"2026-12-11 12:00:00,562+0000","service":"test-shared","workspace_id":"ws_01M9JFJY1EZBCXEW6SFPB62332"}
------------------------------ Captured log setup ------------------------------
INFO     test-shared:platform_workspaces.py:195 Default created for the migration
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_feature_boards.py::test_a_walk_that_copied_every_listed_board_names_none_left_out
============================== 1 failed in 0.81s ===============================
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

============================== 1 passed in 0.75s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_feature_boards.py .    [100%]

============================== 1 passed in 0.77s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_feature_boards.py .    [100%]

============================== 1 passed in 0.77s ===============================
```

## Reasons

`test_a_walk_that_copied_every_listed_board_names_none_left_out`: as its name says. Real path: voc-retention's erasure job (jobs/retention/boards.py, boards_rekey.py, runs.py, handler.py) through its handler over moto's tables, and M2's and M3's feature-boards step (scripts/workspaces/migrate_copy.py) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (3 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by me on voc-mp-g's patches (voc-lead.md 04:4x), re-judged here on voc-lead's carry fixes (a +1's tombstone create-only, every terminal write dropping the secret).
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): the replayed Break crashed before the test's own assertion (voc-lead 07:46); the test unchanged, its Break refitted by hand to the same rule, red at its own assertion, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 48's freeze (6e6183324): its rewrites moved the entry's digest; replayed once at the sha, its own Break, red at its own assertion. The Break above is the recorded one, replayed; the Red and Green above are this run's.
