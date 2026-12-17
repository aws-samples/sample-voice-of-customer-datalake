---
item: 7.608.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_bug_hunt_flow.py::test_a_bug_hunt_runs_every_step_with_its_roles_skill_to_the_draft_pull_request
digest: dd1612ad69f63339a0abee3831a866e7fc8b2584f71a167138cded515fa0c1e0
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/3g3c
sha: 46489e50f90811404f99f38f46b82e12312cf818
tree: 2f0adac58e26357d6b5ea53988a193ba3ce8f14c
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_bug_hunt_flow.py::test_a_bug_hunt_runs_every_step_with_its_roles_skill_to_the_draft_pull_request
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 61, f2bcc5d58 (tree a3204a8a), the gate's own pinned command. The author's tree was not edited.

## Break

write_plan stores the plan but no longer records it on the planner's task, so the hunter's task lists only its findings, not the plan it wrote as the run's plan. In the scratch tree:

```diff
--- a/voc-datalake/lambda/engineering/runtime/harness/plan_tools.py
+++ b/voc-datalake/lambda/engineering/runtime/harness/plan_tools.py
@@ -264,2 +264,2 @@
-        return record(key, body,
-                      f'a plan of {len(plan["tasks"])} tasks for {len(plan["requirements"])} requirements')
+        context.store.put(key, body)  # voc-eval2 break
+        return result(json.dumps({'key': key}))  # voc-eval2 break
```

## Red

```
_ test_a_bug_hunt_runs_every_step_with_its_roles_skill_to_the_draft_pull_request _
<scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_bug_hunt_flow.py:679: in test_a_bug_hunt_runs_every_step_with_its_roles_skill_to_the_draft_pull_request
    assert [len(tasks[t].result_keys) for t in ('task-1', 'task-2', 'task-3', 'task-4', 'task-5', 'task-6')] == [
E   assert [1, 1, 1, 2, 1, 1] == [2, 1, 1, 2, 1, 1]
E     
E     At index 0 diff: 1 != 2
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_bug_hunt_flow.py::test_a_bug_hunt_runs_every_step_with_its_roles_skill_to_the_draft_pull_request
============================== 1 failed in 4.90s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_bug_hunt_flow.py::test_a_bug_hunt_runs_every_step_with_its_roles_skill_to_the_draft_pull_request
============================== 1 passed in 5.51s ===============================
```

```
============================== 1 passed in 5.58s ===============================
```

```
============================== 1 passed in 5.67s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 61 (the engineering model plan and the plan check)'s rules, the one the break above breaks (write_plan stores the plan but no longer records it on the planner's task, so the hunter's task lists only its findings, not the plan it wrote as the run's plan).
- **real_path**: it drives the product's own code (plan_tools.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert [len(tasks[t].result_keys) for t in ('task-1', 'task-2', 'task-3', 'task-4', 'task-5', 'task-6')] == [2, 1, 1, 2, 1, 1]  (in the test function; the hunter's task-1 has 1)
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Refitted** by voc-eval2/1 at 46489e50f90811404f99f38f46b82e12312cf818: the Break above is the earlier one's rule on the code as 462e139dc left it (write_plan stores the plan but no longer records it on the task, its body now built first); the earlier diff no longer placed.
- **Judged again** by voc-eval2/1 on tree 2f0adac5 at 46489e50f90811404f99f38f46b82e12312cf818 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
