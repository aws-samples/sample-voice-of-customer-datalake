---
item: 7.608.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_plan_tools.py::test_a_round_the_conductor_stops_for_a_person_never_holds_the_next_review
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_plan_tools.py::test_a_round_the_conductor_stops_for_a_person_never_holds_the_next_review
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 61, f2bcc5d58 (tree a3204a8a), the gate's own pinned command. The author's tree was not edited.

## Break

A plan reviewer's task counts any review it lists, not only its own holder's, so a task no agent holds (or held by another agent) holds the next review as a request for changes. In the scratch tree:

```diff
--- a/voc-datalake/lambda/engineering/runtime/harness/plan_tools.py
+++ b/voc-datalake/lambda/engineering/runtime/harness/plan_tools.py
@@ -154,1 +154,1 @@
-             and match['run'] == run_id and task.agent and match['agent'] == task.agent]
+             and match['run'] == run_id]  # voc-eval2 break
```

## Red

```
__ test_a_round_the_conductor_stops_for_a_person_never_holds_the_next_review ___
<scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_plan_tools.py:446: in test_a_round_the_conductor_stops_for_a_person_never_holds_the_next_review
    assert not tools.call('post_task', REVIEW_POST).error
E   assert not True
E    +  where True = ToolResult(text="post_task refused: the newest plan is the one the plan reviewer asked to change: its planner writes i...nded without writing it, finish saying so: a person decides", error=True, finished=None, checkpoint=None, paused=False).error
E    +    where ToolResult(text="post_task refused: the newest plan is the one the plan reviewer asked to change: its planner writes i...nded without writing it, finish saying so: a person decides", error=True, finished=None, checkpoint=None, paused=False) = call('post_task', {'role': 'plan-reviewer', 'title': 'Review the plan', 'instructions': 'Review the plan: see the board.', 'step': 'check'})
E    +      where call = <engineering.runtime.harness.tools.ToolBox object at 0xfbf9548fce10>.call
FAILED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_plan_tools.py::test_a_round_the_conductor_stops_for_a_person_never_holds_the_next_review
============================== 1 failed in 0.74s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_plan_tools.py::test_a_round_the_conductor_stops_for_a_person_never_holds_the_next_review
============================== 1 passed in 0.68s ===============================
```

```
============================== 1 passed in 0.68s ===============================
```

```
============================== 1 passed in 0.71s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 61 (the engineering model plan and the plan check)'s rules, the one the break above breaks (a plan reviewer's task counts any review it lists, not only its own holder's, so a task no agent holds (or held by another agent) holds the next review as a request for changes).
- **real_path**: it drives the product's own code (plan_tools.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert not tools.call('post_task', REVIEW_POST).error  (the second one, after the board is extended; in the test function)
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree a3f42673 at 4eb4d7caf18563639092f51a545aad77e6f5cd79 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
