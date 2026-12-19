---
item: 7.608.00
test: voc-datalake/lambda/engineering/test/test_readiness.py::test_a_plan_checks_reviewer_and_planner_are_roles_the_flow_runs
digest: 69209c10066c76f07f3623fdd7f2860b41584f9932f6c1c83e084b58a19e3326
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/3g3c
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

The engineering model plan's part B, the plan check (train 61; voc-lead's 17:49: option P, the plan as a record, at most two returns to the planner, then a person).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/test/test_readiness.py::test_a_plan_checks_reviewer_and_planner_are_roles_the_flow_runs
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 61, f2bcc5d58 (tree a3204a8a), the gate's own pinned command. The author's tree was not edited.

## Break

flow_roles no longer finds a flow's plan check steps, so neither the plan reviewer nor a check's planner is counted among the roles the flow runs (the reviewer's skill is never required on the image). In the scratch tree:

```diff
--- a/voc-datalake/lambda/engineering/readiness.py
+++ b/voc-datalake/lambda/engineering/readiness.py
@@ -356,1 +356,1 @@
-    checks = [node for node in nodes if node.get('type') == 'plan_check']
+    checks = [node for node in nodes if node.get('type') == 'plan_checks']  # voc-eval2 break
```

## Red

```
_______ test_a_plan_checks_reviewer_and_planner_are_roles_the_flow_runs ________
<scratch>/voc-datalake/lambda/engineering/test/test_readiness.py:530: in test_a_plan_checks_reviewer_and_planner_are_roles_the_flow_runs
    assert {'plan-reviewer', 'hunter'} <= flow_roles(_definition('hunter'))
E   AssertionError: assert {'hunter', 'plan-reviewer'} <= frozenset({'b...r', 'hunter'})
E     
E     Extra items in the left set:
E     'plan-reviewer'
FAILED <scratch>/voc-datalake/lambda/engineering/test/test_readiness.py::test_a_plan_checks_reviewer_and_planner_are_roles_the_flow_runs
============================== 1 failed in 1.36s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/test/test_readiness.py::test_a_plan_checks_reviewer_and_planner_are_roles_the_flow_runs
============================== 1 passed in 1.37s ===============================
```

```
============================== 1 passed in 1.34s ===============================
```

```
============================== 1 passed in 1.34s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 61 (the engineering model plan and the plan check)'s rules, the one the break above breaks (flow_roles no longer finds a flow's plan check steps, so neither the plan reviewer nor a check's planner is counted among the roles the flow runs (the reviewer's skill is never required on the image)).
- **real_path**: it drives the product's own code (readiness.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert {'plan-reviewer', 'hunter'} <= flow_roles(_definition('hunter')) fails (in the test function).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree c3c8540f at e25cf614918ad899bc071cee3ad20432c762d71a (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
