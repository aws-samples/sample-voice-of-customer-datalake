---
item: 7.616.00
test: voc-datalake/lambda/engineering/runtime/test/test_judgement_fable.py::test_on_kiro_with_a_listed_fable_the_seat_runs_that_name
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_judgement_fable.py::test_on_kiro_with_a_listed_fable_the_seat_runs_that_name
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (e25cf6149 with 7.616.00 applied, unstaged) at e25cf614918ad899bc071cee3ad20432c762d71a (tree c3c8540f), the gate's own pinned command. The author's tree was not edited.

## Break

A Kiro seat takes the first listed model, Fable or not (my pre-judge's t616.json#j3). In the scratch tree:

```diff
--- a/voc-datalake/lambda/engineering/judgement_fable.py
+++ b/voc-datalake/lambda/engineering/judgement_fable.py
@@ -70,1 +70,1 @@
-    return next((name for name in listed if native_only(name)), None)
+    return next(iter(listed), None)
```

## Red

```
___________ test_on_kiro_with_a_listed_fable_the_seat_runs_that_name ___________
<scratch>/voc-datalake/lambda/engineering/runtime/test/test_judgement_fable.py:62: in test_on_kiro_with_a_listed_fable_the_seat_runs_that_name
    assert applied(ON, _kiro(), LISTED_FABLE).choices == dict.fromkeys(sorted(SEATS), KIRO_FABLE + 'claude-fable-5.2')
E   AssertionError: assert {'commit-revi...pus-5.5', ...} == {'commit-revi...ble-5.2', ...}
E     
E     Differing items:
E     {'coordinator': 'kiro-fable:claude-opus-5.5'} != {'coordinator': 'kiro-fable:claude-fable-5.2'}
E     {'plan-reviewer': 'kiro-fable:claude-opus-5.5'} != {'plan-reviewer': 'kiro-fable:claude-fable-5.2'}
E     {'hunter': 'kiro-fable:claude-opus-5.5'} != {'hunter': 'kiro-fable:claude-fable-5.2'}
E     {'commit-reviewer': 'kiro-fable:claude-opus-5.5'} != {'commit-reviewer': 'kiro-fable:claude-fable-5.2'}
E     {'pr-reviewer': 'kiro-fable:claude-opus-5.5'} != {'pr-reviewer': 'kiro-fable:claude-fable-5.2'}
E     {'final-go': 'kiro-fable:claude-opus-5.5'} != {'final-go': 'kiro-fable:claude-fable-5.2'}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_judgement_fable.py::test_on_kiro_with_a_listed_fable_the_seat_runs_that_name
============================== 1 failed in 0.60s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_judgement_fable.py::test_on_kiro_with_a_listed_fable_the_seat_runs_that_name
============================== 1 passed in 0.54s ===============================
```

```
============================== 1 passed in 0.54s ===============================
```

```
============================== 1 passed in 0.54s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.616.00 (Fable for the judgement seats; a workspace's every counter swept at its delete)'s rules, the one the break above breaks (a Kiro seat takes the first listed model, Fable or not (my pre-judge's t616.json#j3)).
- **real_path**: it drives the product's own code (judgement_fable.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
