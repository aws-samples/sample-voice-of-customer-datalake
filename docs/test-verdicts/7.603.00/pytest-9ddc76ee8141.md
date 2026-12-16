---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_counters.py::test_the_drift_read_runs_after_the_writes_and_a_fault_there_leaves_the_note_unread
digest: cd49f2cd0f8877c3b377bcd8ee74e288a397983991d35f0c67bde1585533743f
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_counters.py::test_the_drift_read_runs_after_the_writes_and_a_fault_there_leaves_the_note_unread
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

A fault in the deployment's stored-rows read no longer marks the note unread, breaking the rule that such a fault leaves the note unread. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_counters.py
+++ b/voc-datalake/scripts/workspaces/migration_counters.py
@@ -175,1 +175,1 @@
-        return {'drift_unread': True}
+        return {'drift_unread': False}  # voc-eval2 break
```

## Red

```
_ test_the_drift_read_runs_after_the_writes_and_a_fault_there_leaves_the_note_unread _
<scratch>/voc-datalake/lambda/shared/test/test_migration_counters.py:327: in test_the_drift_read_runs_after_the_writes_and_a_fault_there_leaves_the_note_unread
    assert (answer.get('status'), answer.get('drift_unread')) == ('ready', True)
E   AssertionError: assert ('ready', False) == ('ready', True)
E     
E     At index 1 diff: False != True
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_counters.py::test_the_drift_read_runs_after_the_writes_and_a_fault_there_leaves_the_note_unread
============================== 1 failed in 0.64s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_counters.py::test_the_drift_read_runs_after_the_writes_and_a_fault_there_leaves_the_note_unread
============================== 1 passed in 0.61s ===============================
```

```
============================== 1 passed in 0.62s ===============================
```

```
============================== 1 passed in 0.62s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (a fault in the deployment's stored-rows read no longer marks the note unread, breaking the rule that such a fault leaves the note unread.).
- **real_path**: it drives the product's own code (migration_counters.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert (answer['status'], answer['drift_unread']) == ('ready', True) fails with ('ready', False)
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
