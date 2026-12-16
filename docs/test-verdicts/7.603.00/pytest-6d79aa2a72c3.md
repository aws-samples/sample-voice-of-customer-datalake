---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migrate_freeze_check_script.py::test_a_freeze_whose_check_cannot_be_put_stops_named_before_its_row_lands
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_freeze_check_script.py::test_a_freeze_whose_check_cannot_be_put_stops_named_before_its_row_lands
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

The new freeze row is put before its check, so a run that cannot put the check still refuses freeze_alarm_not_set but only after its row has landed. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migrate_cutover.py
+++ b/voc-datalake/scripts/workspaces/migrate_cutover.py
@@ -495,5 +495,5 @@
-    if not store.schedule_freeze_check(holder):
-        return None, False, FREEZE_ALARM_NOT_SET
-    row = freeze_row_for(holder, now(), release=store.release(), operator=store.operator())
-    if store.put_freeze(row):
-        return row, False, None
+    row = freeze_row_for(holder, now(), release=store.release(), operator=store.operator())
+    if store.put_freeze(row):
+        if not store.schedule_freeze_check(holder):  # voc-eval2 break
+            return None, False, FREEZE_ALARM_NOT_SET
+        return row, False, None
```

## Red

```
___ test_a_freeze_whose_check_cannot_be_put_stops_named_before_its_row_lands ___
<scratch>/voc-datalake/lambda/shared/test/test_migrate_freeze_check_script.py:63: in test_a_freeze_whose_check_cannot_be_put_stops_named_before_its_row_lands
    assert not any(call[0] in ('put_freeze', 'sleep') for call in fake.calls)   # no row, no wait
    ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   assert not True
E    +  where True = any(<generator object test_a_freeze_whose_check_cannot_be_put_stops_named_before_its_row_lands.<locals>.<genexpr> at 0xfa7363b190e0>)
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_freeze_check_script.py::test_a_freeze_whose_check_cannot_be_put_stops_named_before_its_row_lands
============================== 1 failed in 0.51s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_freeze_check_script.py::test_a_freeze_whose_check_cannot_be_put_stops_named_before_its_row_lands
============================== 1 passed in 0.48s ===============================
```

```
============================== 1 passed in 0.80s ===============================
```

```
============================== 1 passed in 0.48s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (the new freeze row is put before its check, so a run that cannot put the check still refuses freeze_alarm_not_set but only after its row has landed.).
- **real_path**: it drives the product's own code (migrate_cutover.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert not any(call[0] in ('put_freeze', 'sleep') for call in fake.calls) fails (a put_freeze call is recorded)
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
