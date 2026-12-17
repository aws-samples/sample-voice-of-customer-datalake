---
item: 7.608.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_plan_tools.py::test_the_plan_reviewer_approves_a_plan_with_no_patch_and_finishes_done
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_plan_tools.py::test_the_plan_reviewer_approves_a_plan_with_no_patch_and_finishes_done
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 61, f2bcc5d58 (tree a3204a8a), the gate's own pinned command. The author's tree was not edited.

## Break

Every reviewer role, the plan reviewer too, must name a submitted patch to approve, so a plan reviewer can never approve a plan with no patch. In the scratch tree:

```diff
--- a/voc-datalake/lambda/engineering/runtime/harness/review_tools.py
+++ b/voc-datalake/lambda/engineering/runtime/harness/review_tools.py
@@ -266,1 +266,1 @@
-    elif context.role == REVIEWS_A_PATCH:
+    elif context.role in REVIEW_ROLES:  # voc-eval2 break
```

## Red

```
____ test_the_plan_reviewer_approves_a_plan_with_no_patch_and_finishes_done ____
<scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_plan_tools.py:335: in test_the_plan_reviewer_approves_a_plan_with_no_patch_and_finishes_done
    assert 'is for a plan you read: read it with read_plan first' in unread.text
E   assert 'is for a plan you read: read it with read_plan first' in "write_review refused: your task names no submitted patch, so there is no change to read: write_review could_not_review, saying so (a commit reviewer's task names the fixer's or builder's patch)"
E    +  where "write_review refused: your task names no submitted patch, so there is no change to read: write_review could_not_review, saying so (a commit reviewer's task names the fixer's or builder's patch)" = ToolResult(text="write_review refused: your task names no submitted patch, so there is no change to read: write_review...ommit reviewer's task names the fixer's or builder's patch)", error=True, finished=None, checkpoint=None, paused=False).text
FAILED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_plan_tools.py::test_the_plan_reviewer_approves_a_plan_with_no_patch_and_finishes_done
============================== 1 failed in 0.82s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_plan_tools.py::test_the_plan_reviewer_approves_a_plan_with_no_patch_and_finishes_done
============================== 1 passed in 0.80s ===============================
```

```
============================== 1 passed in 0.71s ===============================
```

```
============================== 1 passed in 0.69s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 61 (the engineering model plan and the plan check)'s rules, the one the break above breaks (every reviewer role, the plan reviewer too, must name a submitted patch to approve, so a plan reviewer can never approve a plan with no patch).
- **real_path**: it drives the product's own code (review_tools.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert 'is for a plan you read: read it with read_plan first' in unread.text fails (the refusal is NO_PATCH; in the test function).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree a3f42673 at 4eb4d7caf18563639092f51a545aad77e6f5cd79 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
