---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_rollback_rows.py::test_a_row_the_rules_refuse_stops_by_the_rollbacks_own_name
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_rollback_rows.py::test_a_row_the_rules_refuse_stops_by_the_rollbacks_own_name
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

A row the copy's rules refuse is named by step 7's last_check_row_refused instead of the rollback's own rollback_row_refused. In the scratch tree:.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_rollback_compare.py b/voc-datalake/scripts/workspaces/migration_rollback_compare.py
--- a/voc-datalake/scripts/workspaces/migration_rollback_compare.py
+++ b/voc-datalake/scripts/workspaces/migration_rollback_compare.py
@@ -88,7 +88,7 @@
 
 ROLLBACK_ROWS_DIFFER: Final = 'rollback_rows_differ'
 #: A source the copy's own rules refuse, met by the rows part (step 7's ``last_check_row_refused`` in a rollback).
-ROLLBACK_ROW_REFUSED: Final = 'rollback_row_refused'
+ROLLBACK_ROW_REFUSED: Final = 'last_check_row_refused' # voc-eval2 break
 #: An AWS error in a part (migrate_copy.py's M1 status): the run's own, never a refusal.
 ERROR: Final = m2.m1.ERROR
 #: The notes a part may answer beside ``ready``, kept in the comparison's answer.
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_rollback_rows.py F        [100%]
voc-datalake/lambda/shared/test/test_migration_rollback_rows.py:210: in test_a_row_the_rules_refuse_stops_by_the_rollbacks_own_name
E   AssertionError: assert {'status': 'r...cipants', ...} == {'status': 'r...cipants', ...}
E     
E     Omitting 4 identical items, use -vv to show
E     Differing items:
E     {'reason': 'last_check_row_refused'} != {'reason': 'rollback_row_refused'}
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migration_rollback_rows.py::test_a_row_the_rules_refuse_stops_by_the_rollbacks_own_name
========================= 1 failed, 1 warning in 0.85s =========================
```

## Green

After `migration_rollback_compare.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_rollback_rows.py .        [100%]
========================= 1 passed, 1 warning in 0.95s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_rollback_rows.py .        [100%]
========================= 1 passed, 1 warning in 0.89s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_rollback_rows.py .        [100%]
========================= 1 passed, 1 warning in 0.83s =========================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (a row the copy's rules refuse is named by step 7's last_check_row_refused instead of the rollback's own rollback_row_refused.).
- **real_path**: it drives the product's own code (migration_rollback_compare.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert answered(lambda: _rows(rollback, world), rollback.m2.REFUSALS, 'a refused row') == {'status': 'refused', 'reason': 'rollback_row_refused', 'table': 'voc-participants', 'family': 'participants', 'refused': 'person_malformed'}
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree a760b4aa at a6d0f373d (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.610.00's final carry (at a21d6448c, tree e11753dc), for its own evaluator, voc-eval2: train 7.610.00's final carry edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
