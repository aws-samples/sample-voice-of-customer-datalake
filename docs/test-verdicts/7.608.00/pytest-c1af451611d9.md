---
item: 7.608.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_plan_tools.py::test_the_coordinator_reads_the_approved_plan_to_post_its_tasks_never_a_newer_one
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_plan_tools.py::test_the_coordinator_reads_the_approved_plan_to_post_its_tasks_never_a_newer_one
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 61, f2bcc5d58 (tree a3204a8a), the gate's own pinned command. The author's tree was not edited.

## Break

The coordinator's read_plan serves the newest plan of the run, approved or not, instead of the plan the run's last approving review names. In the scratch tree:

```diff
--- a/voc-datalake/lambda/engineering/runtime/harness/plan_tools.py
+++ b/voc-datalake/lambda/engineering/runtime/harness/plan_tools.py
@@ -270,1 +270,1 @@
-        found = newest_plan(context) if context.role == PLAN_REVIEWER else approved_plan(context)
+        found = newest_plan(context)  # voc-eval2 break
```

## Red

```
_ test_the_coordinator_reads_the_approved_plan_to_post_its_tasks_never_a_newer_one _
<scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_plan_tools.py:473: in test_the_coordinator_reads_the_approved_plan_to_post_its_tasks_never_a_newer_one
    assert tools.call('read_plan', {}).text == NO_PLAN_APPROVED   # (a request for changes approves nothing)
    ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   assert '<<<DATA plan...9ef14b767f>>>' == 'No plan of t... or fix task.'
E     
E     - No plan of this run is approved yet: post no build or fix task.
E     + <<<DATA plan:hunter-4 c91a289ef14b767f>>>
E     + {
E     +  "requirements": [
E     +   {
E     +    "id": "R1",...
E     
E     ...Full output truncated, use '-vv' to show
FAILED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_plan_tools.py::test_the_coordinator_reads_the_approved_plan_to_post_its_tasks_never_a_newer_one
============================== 1 failed in 0.70s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_plan_tools.py::test_the_coordinator_reads_the_approved_plan_to_post_its_tasks_never_a_newer_one
============================== 1 passed in 0.69s ===============================
```

```
============================== 1 passed in 0.68s ===============================
```

```
============================== 1 passed in 0.69s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 61 (the engineering model plan and the plan check)'s rules, the one the break above breaks (the coordinator's read_plan serves the newest plan of the run, approved or not, instead of the plan the run's last approving review names).
- **real_path**: it drives the product's own code (plan_tools.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert tools.call('read_plan', {}).text == NO_PLAN_APPROVED   # (a request for changes approves nothing)  (in the test function; the first such assert, before any plan exists, still passes)
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree a3f42673 at 4eb4d7caf18563639092f51a545aad77e6f5cd79 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
