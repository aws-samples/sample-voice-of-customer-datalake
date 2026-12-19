---
item: 7.617.00
test: voc-datalake/lambda/jobs/workspace_delete/test/test_plans_sweep.py::test_a_workspaces_plans_go_with_every_row_and_an_active_ones_slot_is_given_back
digest: 491f0d49dbcd1ceb1f7c5bc748e83ca8a8989a6363649f0396e4f998b534392d
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g
sha: 243444ff4c3751aeb0bdd501a5eb4e780fb693d0
tree: bdd6e0f86e8b77a439aa031a0ba17b4dc518d3d2
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A workspace's product agents run in it, each run reading its own workspace and acting as its owner, woken by a registry of the workspaces with an agent on. Fable 5.2's price is read from the AWS Pric…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/workspace_delete/test/test_plans_sweep.py::test_a_workspaces_plans_go_with_every_row_and_an_active_ones_slot_is_given_back
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (243444ff4 with every 7.617.00 hand-over through the 17:49 gap tests applied, unstaged) at 243444ff4c3751aeb0bdd501a5eb4e780fb693d0 (tree bdd6e0f8), the gate's own pinned command. The author's tree was not edited.

## Break

The hard delete never cancels an active plan (its slot stays taken, the conductor may write on). In the scratch tree:

```diff
--- a/voc-datalake/lambda/jobs/workspace_delete/sweeps.py
+++ b/voc-datalake/lambda/jobs/workspace_delete/sweeps.py
@@ -1883,1 +1883,1 @@
-        if active and unthrottled(lambda plan_id=plan_id: plans_store.cancel_plan(table, plan_id, now=ctx.now())):
+        if False:
```

## Red

```
_ test_a_workspaces_plans_go_with_every_row_and_an_active_ones_slot_is_given_back _
<scratch>/voc-datalake/lambda/jobs/workspace_delete/test/test_plans_sweep.py:70: in test_a_workspaces_plans_go_with_every_row_and_an_active_ones_slot_is_given_back
    assert active_slots(world.agents, 'sub-ada') == 0
E   AssertionError: assert 1 == 0
E    +  where 1 = active_slots(dynamodb.Table(name='test-agents'), 'sub-ada')
E    +    where dynamodb.Table(name='test-agents') = World(feedback=dynamodb.Table(name='test-feedback'), aggregates=dynamodb.Table(name='test-aggregates'), memory=dynamod...versations'), agents=dynamodb.Table(name='test-agents'), feature_requests=dynamodb.Table(name='test-feature-requests')).agents
FAILED <scratch>/voc-datalake/lambda/jobs/workspace_delete/test/test_plans_sweep.py::test_a_workspaces_plans_go_with_every_row_and_an_active_ones_slot_is_given_back
============================== 1 failed in 3.38s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/workspace_delete/test/test_plans_sweep.py::test_a_workspaces_plans_go_with_every_row_and_an_active_ones_slot_is_given_back
============================== 1 passed in 3.48s ===============================
```

```
============================== 1 passed in 3.45s ===============================
```

```
============================== 1 passed in 3.23s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.617.00 (a workspace's product agents run in it)'s rules, the one the break above breaks (the hard delete never cancels an active plan (its slot stays taken, the conductor may write on)).
- **real_path**: it drives the product's own code (sweeps.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
