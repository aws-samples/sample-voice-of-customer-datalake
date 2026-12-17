---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migrate_freeze_check_script.py::test_after_any_renewal_the_check_is_due_later_than_the_lock_goes_stale
digest: 6df0e38d9a498c388ad211ad1acd1ac60a253dfbe69c9ca45d18d9fbaa91bc00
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_freeze_check_script.py::test_after_any_renewal_the_check_is_due_later_than_the_lock_goes_stale
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

The push threshold drops under the lock's hour of staleness, so after a renewal the check can be due while a dead run's lock still reads live. In the scratch tree:.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_hold_alarm.py b/voc-datalake/scripts/workspaces/migrate_hold_alarm.py
--- a/voc-datalake/scripts/workspaces/migrate_hold_alarm.py
+++ b/voc-datalake/scripts/workspaces/migrate_hold_alarm.py
@@ -58,7 +58,7 @@
 FREEZE_SCHEDULE_PREFIX: Final = 'm3-freeze-'
 MODE_FREEZE_CHECK: Final = 'migration_freeze_check'
 FREEZE_CHECK_AFTER: Final = timedelta(minutes=105)
-FREEZE_CHECK_PUSH_WITHIN: Final = timedelta(minutes=75)
+FREEZE_CHECK_PUSH_WITHIN: Final = timedelta(minutes=45)  # voc-eval2 break
 
 
 def _named(prefix: str, freeze_holder: str) -> str:
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_freeze_check_script.py F    [100%]
voc-datalake/lambda/shared/test/test_migrate_freeze_check_script.py:117: in test_after_any_renewal_the_check_is_due_later_than_the_lock_goes_stale
E   AssertionError: assert (datetime.datetime(2026, 12, 7, 21, 45, tzinfo=datetime.timezone.utc) - datetime.datetime(2026, 12, 7, 20, 45, tzinfo=datetime.timezone.utc)) > datetime.timedelta(seconds=3600)
E    +  where datetime.datetime(2026, 12, 7, 21, 45, tzinfo=datetime.timezone.utc) = FreezeCheckWiring(found=<function test_after_any_renewal_the_check_is_due_later_than_the_lock_goes_stale.<locals>.<lam...0xe6fedfc7bed0>, armed='migration-m3-abc123', due=datetime.datetime(2026, 12, 7, 21, 45, tzinfo=datetime.timezone.utc)).due
FAILED voc-datalake/lambda/shared/test/test_migrate_freeze_check_script.py::test_after_any_renewal_the_check_is_due_later_than_the_lock_goes_stale
========================= 1 failed, 1 warning in 0.47s =========================
```

## Green

After `migrate_hold_alarm.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_freeze_check_script.py .    [100%]
========================= 1 passed, 1 warning in 0.43s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_freeze_check_script.py .    [100%]
========================= 1 passed, 1 warning in 0.41s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_freeze_check_script.py .    [100%]
========================= 1 passed, 1 warning in 0.42s =========================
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
- **Judged again** by voc-eval2/1 on tree ce091766 at d07d4817f885818a811b738ce093d46a3d95b4aa (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's 00:56 split of d07d4817f's moves.
- **Judged again** by voc-eval/248 on voc-lead's train 7.610.00's final carry (at a21d6448c, tree e11753dc), for its own evaluator, voc-eval2: train 7.610.00's final carry edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
