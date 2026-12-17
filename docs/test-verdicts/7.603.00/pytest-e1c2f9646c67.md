---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_a_freeze_check_left_by_an_aws_error_is_said
digest: 654a557176b489fa2059160032f498060310ad72bf56a1837198e7ee93c4075e
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/3g3c
sha: ab314f6812627aaad5376a2c10408a43b9527db3
tree: 7f93c54a69506de54aa49d11650de9d2bd8c578e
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_a_freeze_check_left_by_an_aws_error_is_said
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

A rollback whose freeze check delete failed reports freeze_check_left false, so the check left behind is no longer said. In the scratch tree:.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_rollback.py b/voc-datalake/scripts/workspaces/migrate_rollback.py
--- a/voc-datalake/scripts/workspaces/migrate_rollback.py
+++ b/voc-datalake/scripts/workspaces/migrate_rollback.py
@@ -386,6 +386,6 @@
         return report(m1.REFUSED, reason=FREEZE_NOT_LIFTED, **shown)
     alarm = {} if store.delete_hold_schedule(freeze_holder) else {'hold_alarm_left': True}
     # 7.603.00 (j): the freeze check of a run that left the row with no hold goes with it too
-    check = {} if store.delete_freeze_check(freeze_holder) else {'freeze_check_left': True}
+    check = {} if store.delete_freeze_check(freeze_holder) else {'freeze_check_left': False}  # voc-eval2 break
     return report(m1.READY, outcome=ROLLED_BACK, freeze_lifted=True, saved_links_dropped=dropped['dropped'],
                   **shown, **alarm, **check)
```

## Red

```
_______________ test_a_freeze_check_left_by_an_aws_error_is_said _______________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_rollback.py:400: in test_a_freeze_check_left_by_an_aws_error_is_said
    assert (report.get('outcome'), report.get('freeze_check_left')) == ('rolled_back', True)
E   AssertionError: assert ('rolled_back', False) == ('rolled_back', True)
E     
E     At index 1 diff: False != True
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_a_freeze_check_left_by_an_aws_error_is_said
============================== 1 failed in 2.12s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_a_freeze_check_left_by_an_aws_error_is_said
============================== 1 passed in 2.09s ===============================
```

```
============================== 1 passed in 2.18s ===============================
```

```
============================== 1 passed in 2.07s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (a rollback whose freeze check delete failed reports freeze_check_left false, so the check left behind is no longer said.).
- **real_path**: it drives the product's own code (migrate_rollback.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert (report['outcome'], report['freeze_check_left']) == ('rolled_back', True) fails with ('rolled_back', False)
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree 7f93c54a at ab314f6812627aaad5376a2c10408a43b9527db3 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-eval's 07:19 claim (voc-mp-d's four carried as ab314f681).
