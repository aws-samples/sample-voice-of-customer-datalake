---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migrate_opening.py::test_a_reread_that_stops_stops_before_the_mark_the_rollback_left_open
digest: 14dc8210b8f64c3d6d115fda189d400e697711e37dc66882abff493c6e96353c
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_opening.py::test_a_reread_that_stops_stops_before_the_mark_the_rollback_left_open
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

The re-read's stop is judged only after step 7 marks itself begun, so a refusing re-read leaves the mark written and the rollback closed. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migrate_opening.py
+++ b/voc-datalake/scripts/workspaces/migrate_opening.py
@@ -217,8 +217,6 @@
-    if read_again.get('status') != cutover.m1.READY:
-        return _injected_stop(read_again, REREAD_REFUSED, STEP_REREAD)
-    # 7.533.00 (round 1's S-2): from here step 7 is forward-only; the freeze row says so, so a resume that stops
-    # after it is resumed again whatever the hold's end (the rollback cannot undo a begun open_writes)
-    if not _renewed(guard):
-        return _stop(LOCK_LOST, STEP_OPENING_BEGUN)
-    if not steps.store.mark_opening_begun(freeze_holder, steps.now().isoformat()):
-        return _stop(OPENING_NOT_MARKED, STEP_OPENING_BEGUN)
+    if not _renewed(guard): # voc-eval2 break
+        return _stop(LOCK_LOST, STEP_OPENING_BEGUN) # voc-eval2 break
+    if not steps.store.mark_opening_begun(freeze_holder, steps.now().isoformat()): # voc-eval2 break
+        return _stop(OPENING_NOT_MARKED, STEP_OPENING_BEGUN) # voc-eval2 break
+    if read_again.get('status') != cutover.m1.READY: # voc-eval2 break
+        return _injected_stop(read_again, REREAD_REFUSED, STEP_REREAD) # voc-eval2 break
```

## Red

```
____ test_a_reread_that_stops_stops_before_the_mark_the_rollback_left_open _____
<scratch>/voc-datalake/lambda/shared/test/test_migrate_opening.py:182: in test_a_reread_that_stops_stops_before_the_mark_the_rollback_left_open
    assert (steps.store.marks, 'opening-begun' in steps.log, 'open-writes' in steps.log) == ([], False, False)
E   AssertionError: assert ([('migration..., True, False) == ([], False, False)
E     
E     At index 0 diff: [('migration-m3-run555', '2026-12-07T19:30:00+00:00')] != []
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_opening.py::test_a_reread_that_stops_stops_before_the_mark_the_rollback_left_open
============================== 1 failed in 0.51s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_opening.py::test_a_reread_that_stops_stops_before_the_mark_the_rollback_left_open
============================== 1 passed in 0.49s ===============================
```

```
============================== 1 passed in 0.49s ===============================
```

```
============================== 1 passed in 0.49s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (the re-read's stop is judged only after step 7 marks itself begun, so a refusing re-read leaves the mark written and the rollback closed.).
- **real_path**: it drives the product's own code (migrate_opening.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert (steps.store.marks, 'opening-begun' in steps.log, 'open-writes' in steps.log) == ([], False, False)
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
