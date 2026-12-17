---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migrate_freeze_check_script.py::test_unfreeze_deletes_the_check_of_the_run_that_left_the_row
digest: 124491f517b53d934f40f6a97f6797d9a11984ef171dfd4fe2a2fe0273c81ef7
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/3g3c
sha: d07d4817f885818a811b738ce093d46a3d95b4aa
tree: ce091766a6d89fbce1887c5d370395e3648e6927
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_freeze_check_script.py::test_unfreeze_deletes_the_check_of_the_run_that_left_the_row
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

Unfreeze lifts the row without deleting the freeze check of the run that left it (the commit's change undone). In the scratch tree:.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_cutover.py b/voc-datalake/scripts/workspaces/migrate_cutover.py
--- a/voc-datalake/scripts/workspaces/migrate_cutover.py
+++ b/voc-datalake/scripts/workspaces/migrate_cutover.py
@@ -1096,7 +1096,7 @@
             return report(m1.REFUSED, reason=MARKED if store.mark_row() is not None else FREEZE_FOREIGN, **shown)
         # no hold alarm to delete (7.540.00): unfreeze lifts only before any mark, and a hold is put only after one;
         # the freeze check of the run that left the row goes with it (7.603.00)
-        left = {} if store.delete_freeze_check(str(frozen['holder'])) else {'freeze_check_left': True}
+        left = {}  # voc-eval2 break
         return report(m1.READY, outcome=UNFROZEN, **shown, **left)
 
     return m2.under_lock(store, holder, report, lift)
```

## Red

```
_________ test_unfreeze_deletes_the_check_of_the_run_that_left_the_row _________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_freeze_check_script.py:127: in test_unfreeze_deletes_the_check_of_the_run_that_left_the_row
    assert checks.calls == [('delete', FREEZE_ROW['holder'])]
E   AssertionError: assert [] == [('delete', '...-m3-earlier')]
E     
E     Right contains one more item: ('delete', 'migration-m3-earlier')
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_freeze_check_script.py::test_unfreeze_deletes_the_check_of_the_run_that_left_the_row
============================== 1 failed in 1.76s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_freeze_check_script.py::test_unfreeze_deletes_the_check_of_the_run_that_left_the_row
============================== 1 passed in 1.74s ===============================
```

```
============================== 1 passed in 1.72s ===============================
```

```
============================== 1 passed in 1.67s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (unfreeze lifts the row without deleting the freeze check of the run that left it (the commit's change undone).).
- **real_path**: it drives the product's own code (migrate_cutover.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert checks.calls == [('delete', 'migration-m3-earlier')] fails with []
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree ce091766 at d07d4817f885818a811b738ce093d46a3d95b4aa (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's 00:56 split of d07d4817f's moves.
