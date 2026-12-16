---
item: 7.608.00
test: voc-datalake/lambda/engineering/orchestration/test/test_orchestration_compile.py::test_the_feature_flow_reviews_the_coordinators_plan_before_its_board_and_learns_from_its_reviewer
digest: 5aac583192d5e8b78292f5665afce2e045330fe1b9b17effb4968848155f9e1f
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/orchestration/test/test_orchestration_compile.py::test_the_feature_flow_reviews_the_coordinators_plan_before_its_board_and_learns_from_its_reviewer
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 61, f2bcc5d58 (tree a3204a8a), the gate's own pinned command. The author's tree was not edited.

## Break

step_skills names the plan check's planner's skill (coordinator@latest) as check.reviewer instead of its reviewer's. In the scratch tree:

```diff
--- a/voc-datalake/lambda/engineering/orchestration/compile.py
+++ b/voc-datalake/lambda/engineering/orchestration/compile.py
@@ -290,1 +290,1 @@
-            skills[f'{step["id"]}.reviewer'] = str(step['plan_check']['reviewer'])
+            skills[f'{step["id"]}.reviewer'] = f"{step['plan_check']['planner']}@latest"  # voc-eval2 break
```

## Red

```
_ test_the_feature_flow_reviews_the_coordinators_plan_before_its_board_and_learns_from_its_reviewer _
<scratch>/voc-datalake/lambda/engineering/orchestration/test/test_orchestration_compile.py:165: in test_the_feature_flow_reviews_the_coordinators_plan_before_its_board_and_learns_from_its_reviewer
    assert flow['skills']['check.reviewer'] == 'plan-reviewer@latest'
E   AssertionError: assert 'coordinator@latest' == 'plan-reviewer@latest'
E     
E     - plan-reviewer@latest
E     + coordinator@latest
FAILED <scratch>/voc-datalake/lambda/engineering/orchestration/test/test_orchestration_compile.py::test_the_feature_flow_reviews_the_coordinators_plan_before_its_board_and_learns_from_its_reviewer
============================== 1 failed in 0.36s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/orchestration/test/test_orchestration_compile.py::test_the_feature_flow_reviews_the_coordinators_plan_before_its_board_and_learns_from_its_reviewer
============================== 1 passed in 0.33s ===============================
```

```
============================== 1 passed in 0.33s ===============================
```

```
============================== 1 passed in 0.32s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 61 (the engineering model plan and the plan check)'s rules, the one the break above breaks (step_skills names the plan check's planner's skill (coordinator@latest) as check.reviewer instead of its reviewer's).
- **real_path**: it drives the product's own code (compile.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert flow['skills']['check.reviewer'] == 'plan-reviewer@latest'  (in the test function)
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
