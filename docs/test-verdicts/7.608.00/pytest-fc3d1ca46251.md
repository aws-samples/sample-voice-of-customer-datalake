---
item: 7.608.00
test: voc-datalake/lambda/engineering/board/test/test_flow_ops.py::test_the_board_takes_no_fix_before_the_plan_check_passes_then_the_coordinators
digest: 5250c308e4dd06fea8cf02ba0b9c89d72128933d892ec9210f58ffe39c8fe6ce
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/board/test/test_flow_ops.py::test_the_board_takes_no_fix_before_the_plan_check_passes_then_the_coordinators
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 61, f2bcc5d58 (tree a3204a8a), the gate's own pinned command. The author's tree was not edited.

## Break

A first-round approval no longer passes the plan check (it goes back to the reviewer), so the board stays waiting after the reviewer approved. In the scratch tree:

```diff
--- a/voc-datalake/lambda/engineering/flow/conductor.py
+++ b/voc-datalake/lambda/engineering/flow/conductor.py
@@ -682,1 +682,1 @@
-        if rounds and rounds[-1] == APPROVE:
+        if rounds and rounds[-1] == APPROVE and len(rounds) > 1:  # voc-eval2 break
```

## Red

```
_ test_the_board_takes_no_fix_before_the_plan_check_passes_then_the_coordinators _
<scratch>/voc-datalake/lambda/engineering/board/test/test_flow_ops.py:143: in test_the_board_takes_no_fix_before_the_plan_check_passes_then_the_coordinators
    assert (plan.steps['check'].verdict, plan.steps['board'].status) == ('go', 'ready')
E   AssertionError: assert ('', 'waiting') == ('go', 'ready')
E     
E     At index 0 diff: '' != 'go'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/engineering/board/test/test_flow_ops.py::test_the_board_takes_no_fix_before_the_plan_check_passes_then_the_coordinators
============================== 1 failed in 0.55s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/board/test/test_flow_ops.py::test_the_board_takes_no_fix_before_the_plan_check_passes_then_the_coordinators
============================== 1 passed in 0.53s ===============================
```

```
============================== 1 passed in 0.52s ===============================
```

```
============================== 1 passed in 0.52s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 61 (the engineering model plan and the plan check)'s rules, the one the break above breaks (a first-round approval no longer passes the plan check (it goes back to the reviewer), so the board stays waiting after the reviewer approved).
- **real_path**: it drives the product's own code (conductor.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert (plan.steps['check'].verdict, plan.steps['board'].status) == ('go', 'ready')  (in the test function)
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
