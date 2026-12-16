---
item: 7.608.00
test: voc-datalake/lambda/shared/test/test_workflow_plan_check.py::test_a_plan_check_takes_a_steps_shared_assert_checked_as_on_every_step
digest: 77e882d1296c8e76b11fa9b62d4b803121fb8c32f082a3dcf14d81f2e37c168a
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_workflow_plan_check.py::test_a_plan_check_takes_a_steps_shared_assert_checked_as_on_every_step
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 61, f2bcc5d58 (tree a3204a8a), the gate's own pinned command. The author's tree was not edited.

## Break

A plan check's params.assert is no longer checked as on every other step. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/workflow_engineering.py
+++ b/voc-datalake/lambda/shared/workflow_engineering.py
@@ -498,1 +498,1 @@
-    asserts = 'assert' in params and node_type in ENGINEERING_NODE_TYPES and node_type != NODE_CALL_FLOW
+    asserts = 'assert' in params and node_type in ENGINEERING_NODE_TYPES and node_type not in (NODE_CALL_FLOW, 'plan_check')  # voc-eval2 break
```

## Red

```
____ test_a_plan_check_takes_a_steps_shared_assert_checked_as_on_every_step ____
<scratch>/voc-datalake/lambda/shared/test/test_workflow_plan_check.py:49: in test_a_plan_check_takes_a_steps_shared_assert_checked_as_on_every_step
    assert any('params.assert' in message for message, step in wrong if step == 'check')
E   assert False
E    +  where False = any(<generator object test_a_plan_check_takes_a_steps_shared_assert_checked_as_on_every_step.<locals>.<genexpr> at 0xe3ab2383bca0>)
FAILED <scratch>/voc-datalake/lambda/shared/test/test_workflow_plan_check.py::test_a_plan_check_takes_a_steps_shared_assert_checked_as_on_every_step
============================== 1 failed in 0.33s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_workflow_plan_check.py::test_a_plan_check_takes_a_steps_shared_assert_checked_as_on_every_step
============================== 1 passed in 0.31s ===============================
```

```
============================== 1 passed in 0.30s ===============================
```

```
============================== 1 passed in 0.30s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 61 (the engineering model plan and the plan check)'s rules, the one the break above breaks (a plan check's params.assert is no longer checked as on every other step).
- **real_path**: it drives the product's own code (workflow_engineering.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert any('params.assert' in message for message, step in wrong if step == 'check') fails (in the test function).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
