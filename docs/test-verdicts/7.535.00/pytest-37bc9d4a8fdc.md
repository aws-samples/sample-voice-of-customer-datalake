---
item: 7.535.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_feature_boards.py::test_a_walk_that_copied_every_listed_board_names_none_left_out
digest: 87abaebb559d067aacfffc3b5bfddba5a36f4cb073e41da2e4f18005208dbf9f
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-g/author
sha: e25cf6149
tree: c3c8540fc1306be5483958bff5eed7c0f6b85998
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
--- a/voc-datalake/scripts/workspaces/migration_feature_boards.py
+++ b/voc-datalake/scripts/workspaces/migration_feature_boards.py
@@ -283,6 +283,7 @@
             missing.append(board_id)
         else:
             boards.append(copy)
+            missing.append(board_id)  # voc-eval3 break
     row = audience_row(boards)
     if there is not None and {name: there.get(name) for name in AUDIENCE_FIELDS} == row:
         return UNCHANGED, missing
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_feature_boards.py F    [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_feature_boards.py:465: in test_a_walk_that_copied_every_listed_board_names_none_left_out
E   AssertionError: assert ('rebuilt', [... 'brd_sales']) == ('rebuilt', [])
E     
E     At index 1 diff: ['brd_0a1b2c3d', 'brd_5e6f7a8b', 'brd_sales'] != []
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_feature_boards.py::test_a_walk_that_copied_every_listed_board_names_none_left_out
========================= 1 failed, 1 warning in 1.01s =========================
```

## Green

After `migration_feature_boards.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_feature_boards.py .    [100%]
========================= 1 passed, 1 warning in 0.86s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_feature_boards.py .    [100%]
========================= 1 passed, 1 warning in 0.84s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_feature_boards.py .    [100%]
========================= 1 passed, 1 warning in 0.84s =========================
```

## Reasons

`test_a_walk_that_copied_every_listed_board_names_none_left_out`: as its name says. Real path: voc-retention's erasure job (jobs/retention/boards.py, boards_rekey.py, runs.py, handler.py) through its handler over moto's tables, and M2's and M3's feature-boards step (scripts/workspaces/migrate_copy.py) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (3 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by me on voc-mp-g's patches (voc-lead.md 04:4x), re-judged here on voc-lead's carry fixes (a +1's tombstone create-only, every terminal write dropping the secret).
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): the replayed Break crashed before the test's own assertion (voc-lead 07:46); the test unchanged, its Break refitted by hand to the same rule, red at its own assertion, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 48's freeze (6e6183324): its rewrites moved the entry's digest; replayed once at the sha, its own Break, red at its own assertion. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at dd2bfd2a0, tree 25d6973d), for its own evaluator, voc-eval3: train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149, tree c3c8540f): train 7.616.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
