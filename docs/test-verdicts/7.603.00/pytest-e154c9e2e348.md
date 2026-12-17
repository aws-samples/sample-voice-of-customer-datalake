---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_rollback_rows.py::test_with_nothing_changed_the_rows_compare_alike_and_nothing_is_written
digest: f93f86e33cce7502605a6513aa4ef7386fd5315a59cdfb4b729f9fecda713c0c
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/3g3c
sha: a21d6448c
tree: e11753dcf04c1787d0ce212e5520c8bbcd665b41
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

M3's code (train 62, the owner's yes of 12-14 20:25; voc-lead's 20:26): the pieces run --apply --hold and resume --apply need before their refusal is lifted.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_rollback_rows.py::test_with_nothing_changed_the_rows_compare_alike_and_nothing_is_written
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

The differences test is flipped, so rows that compare alike refuse rollback_rows_differ (with an empty list) instead of answering ready. In the scratch tree:.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_rollback_compare.py b/voc-datalake/scripts/workspaces/migration_rollback_compare.py
--- a/voc-datalake/scripts/workspaces/migration_rollback_compare.py
+++ b/voc-datalake/scripts/workspaces/migration_rollback_compare.py
@@ -320,7 +320,7 @@
             back.extend({'table': table, **entry} for entry in found.back)
     except verify.LockLost:
         return {'status': verify.REFUSED, 'reason': verify.LOCK_LOST}
-    if differences:
+    if not differences: # voc-eval2 break
         return {'status': verify.REFUSED, 'reason': ROLLBACK_ROWS_DIFFER, 'differences': _by_family(differences)}
     erased = {name: dict(sorted(counts.items())) for name, counts in notes.items() if counts}
     return {'status': verify.READY, 'summary': {'tables_compared': len(tables)},
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_rollback_rows.py F        [100%]
voc-datalake/lambda/shared/test/test_migration_rollback_rows.py:81: in test_with_nothing_changed_the_rows_compare_alike_and_nothing_is_written
E   AssertionError: assert {'status': 'r...ferences': []} == {'status': 'r...compared': 1}}
E     
E     Differing items:
E     {'status': 'refused'} != {'status': 'ready'}
E     Left contains 2 more items:
E     {'differences': [], 'reason': 'rollback_rows_differ'}
E     Right contains 1 more item:
E     {'summary': {'tables_compared': 1}}
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migration_rollback_rows.py::test_with_nothing_changed_the_rows_compare_alike_and_nothing_is_written
========================= 1 failed, 1 warning in 0.85s =========================
```

## Green

After `migration_rollback_compare.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_rollback_rows.py .        [100%]
========================= 1 passed, 1 warning in 0.84s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_rollback_rows.py .        [100%]
========================= 1 passed, 1 warning in 0.83s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_rollback_rows.py .        [100%]
========================= 1 passed, 1 warning in 0.87s =========================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (the differences test is flipped, so rows that compare alike refuse rollback_rows_differ (with an empty list) instead of answering ready.).
- **real_path**: it drives the product's own code (migration_rollback_compare.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert _rows(rollback, world) == {'status': 'ready', 'summary': {'tables_compared': 1}}
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree a760b4aa at a6d0f373d (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.610.00's final carry (at a21d6448c, tree e11753dc), for its own evaluator, voc-eval2: train 7.610.00's final carry edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
