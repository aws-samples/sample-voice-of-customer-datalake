---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migrate_opening_drift.py::test_a_note_left_unread_is_said_never_read_as_no_drift
digest: 41c116ad1f0cd11fbb8e236037f3942d630a692edf8f973c5b6a3ebeac64151a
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_opening_drift.py::test_a_note_left_unread_is_said_never_read_as_no_drift
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

The opening reports an unread drift note as False, so an unread note reads as no drift in the run's answer. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migrate_opening.py
+++ b/voc-datalake/scripts/workspaces/migrate_opening.py
@@ -235,1 +235,1 @@
-        drift['counters_drift_unread'] = True
+        drift['counters_drift_unread'] = False   # voc-eval2 break
```

## Red

```
____________ test_a_note_left_unread_is_said_never_read_as_no_drift ____________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_opening_drift.py:26: in test_a_note_left_unread_is_said_never_read_as_no_drift
    assert (answer.get('status'), answer.get('counters_drift_unread')) == ('ready', True)
E   AssertionError: assert ('ready', False) == ('ready', True)
E     
E     At index 1 diff: False != True
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_opening_drift.py::test_a_note_left_unread_is_said_never_read_as_no_drift
============================== 1 failed in 0.50s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_opening_drift.py::test_a_note_left_unread_is_said_never_read_as_no_drift
============================== 1 passed in 0.48s ===============================
```

```
============================== 1 passed in 0.50s ===============================
```

```
============================== 1 passed in 0.49s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (the opening reports an unread drift note as False, so an unread note reads as no drift in the run's answer.).
- **real_path**: it drives the product's own code (migrate_opening.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert (answer['status'], answer['counters_drift_unread']) == ('ready', True) fails with ('ready', False).
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
