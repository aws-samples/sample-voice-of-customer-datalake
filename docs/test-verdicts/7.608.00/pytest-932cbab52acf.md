---
item: 7.608.00
test: voc-datalake/lambda/engineering/orchestration/test/test_orchestration_compile.py::test_the_feature_flow_reviews_the_coordinators_plan_before_its_board_and_learns_from_its_reviewer
digest: da2b2e777f65883da8c8879a2827007c19d20cc1be37a6c9e24ca5ed75d4557c
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/3g3c
sha: 2038bc33e9628ea472cf609b529ced0d01eb6737
tree: 94c6cc19314370b60df82b6a76c1bcea497c79db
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
@@ -292,1 +292,1 @@
-            skills[f'{step["id"]}.reviewer'] = str(step['plan_check']['reviewer'])
+            skills[f'{step["id"]}.reviewer'] = f"{step['plan_check']['planner']}@latest"  # voc-eval2 break
```

## Red

```
_ test_the_feature_flow_reviews_the_coordinators_plan_before_its_board_and_learns_from_its_reviewer _
<scratch>/voc-datalake/lambda/engineering/orchestration/test/test_orchestration_compile.py:166: in test_the_feature_flow_reviews_the_coordinators_plan_before_its_board_and_learns_from_its_reviewer
    assert flow['skills']['check.reviewer'] == 'plan-reviewer@latest'
E   AssertionError: assert 'coordinator@latest' == 'plan-reviewer@latest'
E     
E     - plan-reviewer@latest
E     + coordinator@latest
FAILED <scratch>/voc-datalake/lambda/engineering/orchestration/test/test_orchestration_compile.py::test_the_feature_flow_reviews_the_coordinators_plan_before_its_board_and_learns_from_its_reviewer
============================== 1 failed in 1.24s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/orchestration/test/test_orchestration_compile.py::test_the_feature_flow_reviews_the_coordinators_plan_before_its_board_and_learns_from_its_reviewer
============================== 1 passed in 1.22s ===============================
```

```
============================== 1 passed in 1.24s ===============================
```

```
============================== 1 passed in 1.23s ===============================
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
- **Judged again** by voc-eval2/1 on tree 94c6cc19 at 2038bc33e9628ea472cf609b529ced0d01eb6737 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
