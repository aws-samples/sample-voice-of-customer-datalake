---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migrate_switch.py::test_switch_on_names_every_function_still_carrying_it_or_not_finished
digest: 1d1117401f047927795b6bb1c10aaccca4853e30066c99805e7aa4340106fd8b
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_switch.py::test_switch_on_names_every_function_still_carrying_it_or_not_finished
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

switch_on no longer names a function whose last update has not finished unless its switch is on, so fn-busy (off, InProgress) is dropped. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migrate_switch.py
+++ b/voc-datalake/scripts/workspaces/migrate_switch.py
@@ -163,1 +163,1 @@
-            None if report.successful else NOT_UPDATED
+            None if report.successful or not report.on else NOT_UPDATED  # voc-eval2 break
```

## Red

```
____ test_switch_on_names_every_function_still_carrying_it_or_not_finished _____
<scratch>/voc-datalake/lambda/shared/test/test_migrate_switch.py:238: in test_switch_on_names_every_function_still_carrying_it_or_not_finished
    assert switch.switch_on(reports) == ['fn-busy: its last update is not Successful', 'fn-on: the switch is on',
E   AssertionError: assert ['fn-on: the ...: unreadable'] == ['fn-busy: it...: unreadable']
E     
E     At index 0 diff: 'fn-on: the switch is on' != 'fn-busy: its last update is not Successful'
E     Right contains one more item: 'fn-x: unreadable'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_switch.py::test_switch_on_names_every_function_still_carrying_it_or_not_finished
============================== 1 failed in 0.46s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_switch.py::test_switch_on_names_every_function_still_carrying_it_or_not_finished
============================== 1 passed in 0.41s ===============================
```

```
============================== 1 passed in 0.42s ===============================
```

```
============================== 1 passed in 0.42s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (switch_on no longer names a function whose last update has not finished unless its switch is on, so fn-busy (off, InProgress) is dropped.).
- **real_path**: it drives the product's own code (migrate_switch.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert switch.switch_on(reports) == ['fn-busy: its last update is not Successful', 'fn-on: the switch is on', 'fn-x: unreadable']  (in the test function)
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
