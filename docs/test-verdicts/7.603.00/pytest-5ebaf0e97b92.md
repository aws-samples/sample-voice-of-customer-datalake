---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migrate_opening.py::test_the_reread_is_the_last_read_before_the_mark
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_opening.py::test_the_reread_is_the_last_read_before_the_mark
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

The participants are re-read before the last check instead of after it, so the last check becomes a read between the re-read and the mark. (Refitted on the carried tree: Only the comment's version tag changed (7.619.00 -> 7.603.00); the pre-judge broke the same rule before the line moved.) In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migrate_opening.py
+++ b/voc-datalake/scripts/workspaces/migrate_opening.py
@@ -210,7 +210,5 @@
-    checked = steps.last_check(held, holder, default)
-    if checked.get('status') != cutover.m1.READY:   # before open_writes drops the saved links (7.505.00's carry)
-        return _injected_stop(checked, LAST_CHECK_REFUSED, STEP_LAST_CHECK)
-    # 7.603.00 (5d-2): the participants read again, the last read before the mark, so an unsubscribe since the last
-    # check reaches default's copy; its stop comes before the mark, so M4's rollback can still undo it
-    reread_at = steps.now()   # the window starts as the re-read begins: a row it walked can change while it walks
-    read_again = steps.reread(held, holder, default)
+    reread_at = steps.now()  # voc-eval2 break
+    read_again = steps.reread(held, holder, default)  # voc-eval2 break
+    checked = steps.last_check(held, holder, default)  # voc-eval2 break
+    if checked.get('status') != cutover.m1.READY:  # voc-eval2 break
+        return _injected_stop(checked, LAST_CHECK_REFUSED, STEP_LAST_CHECK)  # voc-eval2 break
```

## Red

```
_______________ test_the_reread_is_the_last_read_before_the_mark _______________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_opening.py:169: in test_the_reread_is_the_last_read_before_the_mark
    assert [entry for entry in steps.log[reread + 1:steps.log.index('opening-begun')]
E   AssertionError: assert ['last-check:...X2Y4A5B6C7D8'] == []
E     
E     Left contains one more item: 'last-check:migration-m3-run777:ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_opening.py::test_the_reread_is_the_last_read_before_the_mark
============================== 1 failed in 0.95s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_opening.py::test_the_reread_is_the_last_read_before_the_mark
============================== 1 passed in 0.50s ===============================
```

```
============================== 1 passed in 0.50s ===============================
```

```
============================== 1 passed in 0.70s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (the participants are re-read before the last check instead of after it, so the last check becomes a read between the re-read and the mark. (Refitted on the carried tree: Only the comment's version tag changed (7.619.00 -> 7.603.00); the pre-judge broke the same rule before the line moved.)).
- **real_path**: it drives the product's own code (migrate_opening.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert [entry for entry in steps.log[reread + 1:steps.log.index('opening-begun')] if not entry.startswith('renew:')] == [] fails: the last-check entry is there
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
