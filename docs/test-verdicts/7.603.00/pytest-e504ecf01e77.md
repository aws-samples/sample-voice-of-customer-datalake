---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migrate_freeze_check_script.py::test_a_push_that_fails_past_the_margin_stops_the_freeze_as_a_lost_hold_and_lifts_it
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_freeze_check_script.py::test_a_push_that_fails_past_the_margin_stops_the_freeze_as_a_lost_hold_and_lifts_it
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

A wait whose renewal (the lock, then the freeze check's push) fails stops under the wrong reason instead of as a lost hold. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migrate_cutover.py
+++ b/voc-datalake/scripts/workspaces/migrate_cutover.py
@@ -471,1 +471,1 @@
-        return report(m1.REFUSED, reason=LOCK_LOST, **held)
+        return report(m1.REFUSED, reason=REFUSED_UNDER_FREEZE, **held)  # voc-eval2 break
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
============================== 1 failed in 0.51s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_freeze_check_script.py::test_a_push_that_fails_past_the_margin_stops_the_freeze_as_a_lost_hold_and_lifts_it
============================== 1 passed in 0.52s ===============================
```

```
============================== 1 passed in 0.52s ===============================
```

```
============================== 1 passed in 0.52s ===============================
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
