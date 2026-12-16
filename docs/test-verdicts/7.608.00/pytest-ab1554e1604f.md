---
item: 7.608.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_plan_tools.py::test_the_coordinator_posts_no_second_review_of_a_plan_its_reviewer_asked_to_change
digest: 25cc54cef6d36a815974c964acb245bbbf31ae3c371e2e1faf253391a5f8889d
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/3g3c
sha: 76ca25ebf
tree: 5ad220717216015f53c0fec8b9a1dbf905f49350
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_plan_tools.py::test_the_coordinator_posts_no_second_review_of_a_plan_its_reviewer_asked_to_change
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 61, f2bcc5d58 (tree a3204a8a), the gate's own pinned command. The author's tree was not edited.

## Break

sent_back_plans collects the plans a reviewer approved instead of those it asked to change, so the coordinator may post a second review of a sent-back plan. In the scratch tree:

```diff
--- a/voc-datalake/lambda/engineering/runtime/harness/plan_tools.py
+++ b/voc-datalake/lambda/engineering/runtime/harness/plan_tools.py
@@ -147,1 +147,1 @@
-    return {plan for verdict, plan in _judged(context, step) if verdict == REQUEST_CHANGES}
+    return {plan for verdict, plan in _judged(context, step) if verdict == APPROVE}  # voc-eval2 break
```

## Red

```
_ test_the_coordinator_posts_no_second_review_of_a_plan_its_reviewer_asked_to_change _
<scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_plan_tools.py:403: in test_the_coordinator_posts_no_second_review_of_a_plan_its_reviewer_asked_to_change
    assert again.error
E   assert False
E    +  where False = ToolResult(text='{"task_id": "task-3"}', error=False, finished=None, checkpoint=None, paused=False).error
FAILED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_plan_tools.py::test_the_coordinator_posts_no_second_review_of_a_plan_its_reviewer_asked_to_change
============================== 1 failed in 0.66s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_plan_tools.py::test_the_coordinator_posts_no_second_review_of_a_plan_its_reviewer_asked_to_change
============================== 1 passed in 0.62s ===============================
```

```
============================== 1 passed in 0.63s ===============================
```

```
============================== 1 passed in 0.64s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 61 (the engineering model plan and the plan check)'s rules, the one the break above breaks (sent_back_plans collects the plans a reviewer approved instead of those it asked to change, so the coordinator may post a second review of a sent-back plan).
- **real_path**: it drives the product's own code (plan_tools.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert again.error  (in the test function)
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree 5ad22071 at 76ca25ebf (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
