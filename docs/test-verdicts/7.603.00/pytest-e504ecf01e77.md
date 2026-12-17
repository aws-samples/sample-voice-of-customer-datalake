---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migrate_freeze_check_script.py::test_a_push_that_fails_past_the_margin_stops_the_freeze_as_a_lost_hold_and_lifts_it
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_freeze_check_script.py::test_a_push_that_fails_past_the_margin_stops_the_freeze_as_a_lost_hold_and_lifts_it
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

A wait whose renewal (the lock, then the freeze check's push) fails stops under the wrong reason instead of as a lost hold. In the scratch tree:.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_cutover.py b/voc-datalake/scripts/workspaces/migrate_cutover.py
--- a/voc-datalake/scripts/workspaces/migrate_cutover.py
+++ b/voc-datalake/scripts/workspaces/migrate_cutover.py
@@ -479,7 +479,7 @@
     if refused is not None:   # a resumed row whose check could not be put: lifted by ``lifted``
         return report(m1.REFUSED, reason=refused, **held)
     if not wait_frozen(store, holder, wait):
-        return report(m1.REFUSED, reason=LOCK_LOST, **held)
+        return report(m1.REFUSED, reason=REFUSED_UNDER_FREEZE, **held)  # voc-eval2 break
     under = dry_run(holder)
     under_freeze = {'status': under.get('status'), 'refused': m2.failed_checks(under)}
     if under.get('status') == m1.ERROR:
```

## Red

```
_ test_a_push_that_fails_past_the_margin_stops_the_freeze_as_a_lost_hold_and_lifts_it _
<scratch>/voc-datalake/lambda/shared/test/test_migrate_freeze_check_script.py:230: in test_a_push_that_fails_past_the_margin_stops_the_freeze_as_a_lost_hold_and_lifts_it
    assert (answer.get('status'), answer.get('reason'), answer.get('freeze_lifted')) == ('refused', 'lock_lost', True)
E   AssertionError: assert ('refused', '...freeze', True) == ('refused', 'lock_lost', True)
E     
E     At index 1 diff: 'refused_under_freeze' != 'lock_lost'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_freeze_check_script.py::test_a_push_that_fails_past_the_margin_stops_the_freeze_as_a_lost_hold_and_lifts_it
============================== 1 failed in 1.68s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_freeze_check_script.py::test_a_push_that_fails_past_the_margin_stops_the_freeze_as_a_lost_hold_and_lifts_it
============================== 1 passed in 1.64s ===============================
```

```
============================== 1 passed in 1.65s ===============================
```

```
============================== 1 passed in 1.63s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (a wait whose renewal (the lock, then the freeze check's push) fails stops under the wrong reason instead of as a lost hold.).
- **real_path**: it drives the product's own code (migrate_cutover.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: the (status, reason, freeze_lifted) tuple assertion fails: reason 'refused_under_freeze' (the constant's value) != 'lock_lost'
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree ce091766 at d07d4817f885818a811b738ce093d46a3d95b4aa (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's 00:56 split of d07d4817f's moves.
