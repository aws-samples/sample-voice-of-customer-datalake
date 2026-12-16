---
item: 7.608.00
test: voc-datalake/lambda/engineering/flow/test/test_conductor_plan_check.py::test_a_resumes_child_takes_a_passed_plan_check_as_passed_and_reaches_its_board
digest: abbfbd10e0cfe30ba9f1b3bf6b25d98139fe111a2d4c036a80ef4ad5e736081e
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/3g3c
sha: f2bcc5d58
tree: a3204a8a3c9d94e093da64173607d95932edfc45
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The engineering model plan's part B, the plan check (train 61; voc-lead's 17:49: option P, the plan as a record, at most two returns to the planner, then a person).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/flow/test/test_conductor_plan_check.py::test_a_resumes_child_takes_a_passed_plan_check_as_passed_and_reaches_its_board
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 61, f2bcc5d58 (tree a3204a8a), the gate's own pinned command. The author's tree was not edited.

## Break

An inherited plan check is done with no verdict, so a Resume's child does not take its pass arrow. In the scratch tree:

```diff
--- a/voc-datalake/lambda/engineering/flow/conductor.py
+++ b/voc-datalake/lambda/engineering/flow/conductor.py
@@ -531,1 +531,1 @@
-            verdict = GO if step.type == 'plan_check' else ''
+            verdict = ''  # voc-eval2 break
```

## Red

```
_ test_a_resumes_child_takes_a_passed_plan_check_as_passed_and_reaches_its_board _
<scratch>/voc-datalake/lambda/engineering/flow/test/test_conductor_plan_check.py:140: in test_a_resumes_child_takes_a_passed_plan_check_as_passed_and_reaches_its_board
    assert (child['check'].status, child['check'].verdict) == (DONE, GO)
E   AssertionError: assert ('done', '') == ('done', 'go')
E     
E     At index 1 diff: '' != 'go'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/engineering/flow/test/test_conductor_plan_check.py::test_a_resumes_child_takes_a_passed_plan_check_as_passed_and_reaches_its_board
============================== 1 failed in 0.33s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/flow/test/test_conductor_plan_check.py::test_a_resumes_child_takes_a_passed_plan_check_as_passed_and_reaches_its_board
============================== 1 passed in 0.28s ===============================
```

```
============================== 1 passed in 0.27s ===============================
```

```
============================== 1 passed in 0.27s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 61 (the engineering model plan and the plan check)'s rules, the one the break above breaks (an inherited plan check is done with no verdict, so a Resume's child does not take its pass arrow).
- **real_path**: it drives the product's own code (conductor.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert (child['check'].status, child['check'].verdict) == (DONE, GO) fails (in the test function).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
