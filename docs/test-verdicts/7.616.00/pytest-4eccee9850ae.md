---
item: 7.616.00
test: voc-datalake/lambda/engineering/runtime/test/test_judgement_fable.py::test_on_with_aws_review_runs_fable_natively_on_every_seat_and_nothing_else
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_judgement_fable.py::test_on_with_aws_review_runs_fable_natively_on_every_seat_and_nothing_else
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (e25cf6149 with 7.616.00 applied, unstaged) at e25cf614918ad899bc071cee3ad20432c762d71a (tree c3c8540f), the gate's own pinned command. The author's tree was not edited.

## Break

A seventh seat (my pre-judge's t616.json#j4). In the scratch tree:

```diff
--- a/voc-datalake/lambda/engineering/judgement_fable.py
+++ b/voc-datalake/lambda/engineering/judgement_fable.py
@@ -82,1 +82,1 @@
-    for seat in sorted(SEATS):
+    for seat in sorted(SEATS | {'fixer'}):
```

## Red

```
__ test_on_with_aws_review_runs_fable_natively_on_every_seat_and_nothing_else __
<scratch>/voc-datalake/lambda/engineering/runtime/test/test_judgement_fable.py:52: in test_on_with_aws_review_runs_fable_natively_on_every_seat_and_nothing_else
    assert applied(ON, RETAINED, []).choices == dict.fromkeys(sorted(SEATS), 'fable')
E   AssertionError: assert {'commit-revi... 'fable', ...} == {'commit-revi... 'fable', ...}
E     
E     Omitting 6 identical items, use -vv to show
E     Left contains 1 more item:
E     {'fixer': 'fable'}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_judgement_fable.py::test_on_with_aws_review_runs_fable_natively_on_every_seat_and_nothing_else
============================== 1 failed in 0.98s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_judgement_fable.py::test_on_with_aws_review_runs_fable_natively_on_every_seat_and_nothing_else
============================== 1 passed in 0.99s ===============================
```

```
============================== 1 passed in 1.03s ===============================
```

```
============================== 1 passed in 0.93s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.616.00 (Fable for the judgement seats; a workspace's every counter swept at its delete)'s rules, the one the break above breaks (a seventh seat (my pre-judge's t616.json#j4)).
- **real_path**: it drives the product's own code (judgement_fable.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree 8e1f81c1 at 956c28fc7da744168f48f4d877bf66b90526081d (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
