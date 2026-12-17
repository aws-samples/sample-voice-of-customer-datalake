---
item: 7.608.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_plan_tools.py::test_the_plan_reviewer_approves_with_no_patch_but_never_past_a_blocking_finding
digest: e78273b4d6a556931110fdc1dda434cf412f5b7df2cd747dd27161deb84489a2
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/3g3c
sha: 4eb4d7caf18563639092f51a545aad77e6f5cd79
tree: a3f426734f65a15a44601bb0b34ac19cccb45081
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_plan_tools.py::test_the_plan_reviewer_approves_with_no_patch_but_never_past_a_blocking_finding
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 61, f2bcc5d58 (tree a3204a8a), the gate's own pinned command. The author's tree was not edited.

## Break

A plan reviewer may approve past a blocking finding it wrote. In the scratch tree:

```diff
--- a/voc-datalake/lambda/engineering/runtime/harness/review_tools.py
+++ b/voc-datalake/lambda/engineering/runtime/harness/review_tools.py
@@ -272,1 +272,1 @@
-    if verdict == APPROVE and blocking:
+    if verdict == APPROVE and blocking and context.role != PLAN_REVIEWER:  # voc-eval2 break
```

## Red

```
_ test_the_plan_reviewer_approves_with_no_patch_but_never_past_a_blocking_finding _
<scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_plan_tools.py:371: in test_the_plan_reviewer_approves_with_no_patch_but_never_past_a_blocking_finding
    assert blocked.error
E   assert False
E    +  where False = ToolResult(text='{"key": "ws/default/runs/01JD3R4NZXQ7Y2W8K4M6P9T0AB/fixer-1/commits/cccccccccccccccccccccccccccccccccccccccc/_review/attempt-1/review.json"}', error=False, finished=None, checkpoint=None, paused=False).error
FAILED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_plan_tools.py::test_the_plan_reviewer_approves_with_no_patch_but_never_past_a_blocking_finding
============================== 1 failed in 0.81s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_plan_tools.py::test_the_plan_reviewer_approves_with_no_patch_but_never_past_a_blocking_finding
============================== 1 passed in 0.72s ===============================
```

```
============================== 1 passed in 0.70s ===============================
```

```
============================== 1 passed in 0.79s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 61 (the engineering model plan and the plan check)'s rules, the one the break above breaks (a plan reviewer may approve past a blocking finding it wrote).
- **real_path**: it drives the product's own code (review_tools.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert blocked.error fails (in the test function).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree a3f42673 at 4eb4d7caf18563639092f51a545aad77e6f5cd79 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
