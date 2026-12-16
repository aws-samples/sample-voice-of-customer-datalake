---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migrate_opening_drift.py::test_the_report_keeps_the_note_as_codes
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_opening_drift.py::test_the_report_keeps_the_note_as_codes
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

The run's report keeps the drift families' names as given instead of as codes, so a name that is no code is not turned into 'unnamed'. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migrate_cutover.py
+++ b/voc-datalake/scripts/workspaces/migrate_cutover.py
@@ -754,1 +754,1 @@
-    kept = [code for code in (_code(item) for item in value) if code is not None]
+    kept = [code for code in (item for item in value) if code is not None]  # voc-eval2 break
```

## Red

```
___________________ test_the_report_keeps_the_note_as_codes ____________________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_opening_drift.py:39: in test_the_report_keeps_the_note_as_codes
    assert (kept.get('counters_drift'), kept.get('counters_drift_rows')) == (['daily_total', 'unnamed'], 2)
E   AssertionError: assert (['daily_tota... a code!'], 2) == (['daily_tota...'unnamed'], 2)
E     
E     At index 0 diff: ['daily_total', 'not a code!'] != ['daily_total', 'unnamed']
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_opening_drift.py::test_the_report_keeps_the_note_as_codes
============================== 1 failed in 0.50s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_opening_drift.py::test_the_report_keeps_the_note_as_codes
============================== 1 passed in 0.48s ===============================
```

```
============================== 1 passed in 0.47s ===============================
```

```
============================== 1 passed in 0.47s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (the run's report keeps the drift families' names as given instead of as codes, so a name that is no code is not turned into 'unnamed'.).
- **real_path**: it drives the product's own code (migrate_cutover.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert (kept['counters_drift'], ...) == (['daily_total', 'unnamed'], 2) fails with (['daily_total', 'not a code!'], 2)
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
