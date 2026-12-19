---
item: 7.616.00
test: voc-datalake/lambda/engineering/runtime/test/test_judgement_fable.py::test_a_start_with_the_setting_off_is_as_before
digest: 63710ff877ff8d11496b56c4f7c3f4f04c017cd7c87dfee8e0535c3338dbb7d4
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g/author
sha: e25cf614918ad899bc071cee3ad20432c762d71a
tree: c3c8540fc1306be5483958bff5eed7c0f6b85998
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A deployment administrator can run the six judgement seats on Fable 5.2, off by default and only where the account's retention allows it; native Fable's follow-ups: the run and start dialogs grey Fab…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_judgement_fable.py::test_a_start_with_the_setting_off_is_as_before
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (e25cf6149 with 7.616.00 applied, unstaged) at e25cf614918ad899bc071cee3ad20432c762d71a (tree c3c8540f), the gate's own pinned command. The author's tree was not edited.

## Break

The start reads the stored setting as on whatever it holds, so both its own guard and `applied`'s pass (voc-mp-g's 04:43: j1 alone leaves the start's own guard holding). In the scratch tree:

```diff
--- a/voc-datalake/lambda/engineering/runtime/handler.py
+++ b/voc-datalake/lambda/engineering/runtime/handler.py
@@ -987,1 +987,1 @@
-    setting = _judgement_fable()
+    setting = judgement_fable.Setting(on=True)  # voc-eval2 break
```

## Red

```
________________ test_a_start_with_the_setting_off_is_as_before ________________
<scratch>/voc-datalake/lambda/engineering/runtime/test/test_judgement_fable.py:112: in test_a_start_with_the_setting_off_is_as_before
    assert handler._start_models({}, '') == ('', {'hunter': 'sonnet'})
E   AssertionError: assert ('', {'commit...sonnet', ...}) == ('', {'hunter': 'sonnet'})
E     
E     At index 1 diff: {'commit-reviewer': 'fable', 'coordinator': 'fable', 'final-go': 'fable', 'hunter': 'sonnet', 'plan-reviewer': 'fable', 'pr-reviewer': 'fable'} != {'hunter': 'sonnet'}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_judgement_fable.py::test_a_start_with_the_setting_off_is_as_before
============================== 1 failed in 0.58s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_judgement_fable.py::test_a_start_with_the_setting_off_is_as_before
============================== 1 passed in 0.55s ===============================
```

```
============================== 1 passed in 0.55s ===============================
```

```
============================== 1 passed in 0.55s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.616.00 (Fable for the judgement seats; a workspace's every counter swept at its delete)'s rules, the one the break above breaks (the start reads the stored setting as on whatever it holds, so both its own guard and `applied`'s pass (voc-mp-g's 04:43: j1 alone leaves the start's own guard holding)).
- **real_path**: it drives the product's own code (handler.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
