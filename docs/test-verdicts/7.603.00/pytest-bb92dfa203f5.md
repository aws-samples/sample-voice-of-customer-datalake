---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migrate_freeze_check_script.py::test_the_wiring_puts_nothing_on_a_deployment_without_the_alarm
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_freeze_check_script.py::test_the_wiring_puts_nothing_on_a_deployment_without_the_alarm
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

A deployment without the alarm reads as the check put, so a run there freezes with no check behind it instead of refusing. In the scratch tree:.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_cutover.py b/voc-datalake/scripts/workspaces/migrate_cutover.py
--- a/voc-datalake/scripts/workspaces/migrate_cutover.py
+++ b/voc-datalake/scripts/workspaces/migrate_cutover.py
@@ -1292,7 +1292,7 @@
             wired = self.found()
         except (ClientError, BotoCoreError):
             return False
-        if wired is None or not wired.put_freeze_check(freeze_holder, due.isoformat()):
+        if wired is not None and not wired.put_freeze_check(freeze_holder, due.isoformat()):  # voc-eval2 break
             return False   # no alarm on this deployment (built before 7.534.00), or an AWS error
         self.armed, self.due = freeze_holder, due
         return True
```

## Red

```
________ test_the_wiring_puts_nothing_on_a_deployment_without_the_alarm ________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_freeze_check_script.py:168: in test_the_wiring_puts_nothing_on_a_deployment_without_the_alarm
    assert script.FreezeCheckWiring(lambda: None, lambda: NOW).schedule(HOLDER) is False
E   AssertionError: assert True is False
E    +  where True = schedule('migration-m3-abc123')
E    +    where schedule = FreezeCheckWiring(found=<function test_the_wiring_puts_nothing_on_a_deployment_without_the_alarm.<locals>.<lambda> at ...0xf425c91cb320>, armed='migration-m3-abc123', due=datetime.datetime(2026, 12, 7, 21, 45, tzinfo=datetime.timezone.utc)).schedule
E    +      where FreezeCheckWiring(found=<function test_the_wiring_puts_nothing_on_a_deployment_without_the_alarm.<locals>.<lambda> at ...0xf425c91cb320>, armed='migration-m3-abc123', due=datetime.datetime(2026, 12, 7, 21, 45, tzinfo=datetime.timezone.utc)) = <class 'migrate_cutover.FreezeCheckWiring'>(<function test_the_wiring_puts_nothing_on_a_deployment_without_the_alarm.<locals>.<lambda> at 0xf425c91cb270>, <function test_the_wiring_puts_nothing_on_a_deployment_without_the_alarm.<locals>.<lambda> at 0xf425c91cb320>)
E    +        where <class 'migrate_cutover.FreezeCheckWiring'> = <module 'migrate_cutover' from '<scratch>/voc-datalake/scripts/workspaces/migrate_cutover.py'>.FreezeCheckWiring
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_freeze_check_script.py::test_the_wiring_puts_nothing_on_a_deployment_without_the_alarm
============================== 1 failed in 1.75s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_freeze_check_script.py::test_the_wiring_puts_nothing_on_a_deployment_without_the_alarm
============================== 1 passed in 1.68s ===============================
```

```
============================== 1 passed in 1.72s ===============================
```

```
============================== 1 passed in 1.67s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (a deployment without the alarm reads as the check put, so a run there freezes with no check behind it instead of refusing.).
- **real_path**: it drives the product's own code (migrate_cutover.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert FreezeCheckWiring(lambda: None, ...).schedule(HOLDER) is False fails with True
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree ce091766 at d07d4817f885818a811b738ce093d46a3d95b4aa (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's 00:56 split of d07d4817f's moves.
