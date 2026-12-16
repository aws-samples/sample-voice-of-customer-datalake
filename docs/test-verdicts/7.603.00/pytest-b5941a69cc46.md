---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migrate_freeze_check_script.py::test_after_any_renewal_the_check_is_due_later_than_the_lock_goes_stale
digest: d6ecc33860bb214cc8545f79f2e5d00ffde03c9fc19b583eb1ac8fc4cd63c44c
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/3g3c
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

M3's code (train 62, the owner's yes of 12-14 20:25; voc-lead's 20:26): the pieces run --apply --hold and resume --apply need before their refusal is lifted.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_freeze_check_script.py::test_after_any_renewal_the_check_is_due_later_than_the_lock_goes_stale
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

The push threshold drops under the lock's hour of staleness, so after a renewal the check can be due while a dead run's lock still reads live. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migrate_hold_alarm.py
+++ b/voc-datalake/scripts/workspaces/migrate_hold_alarm.py
@@ -61,1 +61,1 @@
-FREEZE_CHECK_PUSH_WITHIN: Final = timedelta(minutes=75)
+FREEZE_CHECK_PUSH_WITHIN: Final = timedelta(minutes=45)  # voc-eval2 break
```

## Red

```
____ test_after_any_renewal_the_check_is_due_later_than_the_lock_goes_stale ____
<scratch>/voc-datalake/lambda/shared/test/test_migrate_freeze_check_script.py:117: in test_after_any_renewal_the_check_is_due_later_than_the_lock_goes_stale
    assert wiring.due - clock[0] > stale
E   AssertionError: assert (datetime.datetime(2026, 12, 7, 21, 45, tzinfo=datetime.timezone.utc) - datetime.datetime(2026, 12, 7, 20, 45, tzinfo=datetime.timezone.utc)) > datetime.timedelta(seconds=3600)
E    +  where datetime.datetime(2026, 12, 7, 21, 45, tzinfo=datetime.timezone.utc) = FreezeCheckWiring(found=<function test_after_any_renewal_the_check_is_due_later_than_the_lock_goes_stale.<locals>.<lam...0xf95f9656eae0>, armed='migration-m3-abc123', due=datetime.datetime(2026, 12, 7, 21, 45, tzinfo=datetime.timezone.utc)).due
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_freeze_check_script.py::test_after_any_renewal_the_check_is_due_later_than_the_lock_goes_stale
============================== 1 failed in 0.53s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_freeze_check_script.py::test_after_any_renewal_the_check_is_due_later_than_the_lock_goes_stale
============================== 1 passed in 0.81s ===============================
```

```
============================== 1 passed in 0.48s ===============================
```

```
============================== 1 passed in 0.49s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (the push threshold drops under the lock's hour of staleness, so after a renewal the check can be due while a dead run's lock still reads live.).
- **real_path**: it drives the product's own code (migrate_hold_alarm.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert wiring.due - clock[0] > stale fails at minute 55 (due in 50 minutes against an hour)
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
