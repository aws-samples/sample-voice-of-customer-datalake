---
item: 7.616.00
test: voc-datalake/lambda/engineering/runtime/test/test_judgement_fable.py::test_on_without_aws_review_keeps_opus_and_says_why[none-recorded]
digest: 60b6ff281d84a5b2f719f6e4163895467ddfa593cf2af12c9cb7ae487d90acbc
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g/author
sha: 956c28fc7da744168f48f4d877bf66b90526081d
tree: 8e1f81c183e76440024dc8e7201293b674185a81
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/engineering/runtime/test/test_judgement_fable.py::test_on_without_aws_review_keeps_opus_and_says_why[none-recorded]'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (e25cf6149 with 7.616.00 applied, unstaged) at e25cf614918ad899bc071cee3ad20432c762d71a (tree c3c8540f), the gate's own pinned command. The author's tree was not edited.

## Break

Native Fable without aws_review (my pre-judge's t616.json#j2). In the scratch tree:

```diff
--- a/voc-datalake/lambda/engineering/judgement_fable.py
+++ b/voc-datalake/lambda/engineering/judgement_fable.py
@@ -88,1 +88,1 @@
-        elif native_ok:
+        elif True:
```

## Red

```
______ test_on_without_aws_review_keeps_opus_and_says_why[none-recorded] _______
<scratch>/voc-datalake/lambda/engineering/runtime/test/test_judgement_fable.py:62: in test_on_without_aws_review_keeps_opus_and_says_why
    assert (found.choices, sorted(found.reasons), all(said in reason for reason in found.reasons.values())) == (
E   AssertionError: assert ({'commit-rev.....}, [], True) == ({}, ['commit...iewer'], True)
E     
E     At index 0 diff: {'commit-reviewer': 'fable', 'coordinator': 'fable', 'final-go': 'fable', 'hunter': 'fable', 'plan-reviewer': 'fable', 'pr-reviewer': 'fable'} != {}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_judgement_fable.py::test_on_without_aws_review_keeps_opus_and_says_why[none-recorded]
============================== 1 failed in 0.97s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_judgement_fable.py::test_on_without_aws_review_keeps_opus_and_says_why[none-recorded]
============================== 1 passed in 0.93s ===============================
```

```
============================== 1 passed in 0.95s ===============================
```

```
============================== 1 passed in 0.93s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.616.00 (Fable for the judgement seats; a workspace's every counter swept at its delete)'s rules, the one the break above breaks (native Fable without aws_review (my pre-judge's t616.json#j2)).
- **real_path**: it drives the product's own code (judgement_fable.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree 8e1f81c1 at 956c28fc7da744168f48f4d877bf66b90526081d (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
