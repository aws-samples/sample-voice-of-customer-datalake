---
item: 7.617.00
test: voc-datalake/lambda/api/test/test_agents_workspace.py::TestRunsInAnyWorkspace::test_a_runs_cancel_and_decision_act_in_the_workspaces_own_keys[cancel-None-running-cancelled]
digest: 598e538a7f504f19944c936ca2a3ec92d51f91483642e4b2d1f3b71233b045cb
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



## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_agents_workspace.py::TestRunsInAnyWorkspace::test_a_runs_cancel_and_decision_act_in_the_workspaces_own_keys[cancel-None-running-cancelled]'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (243444ff4 with the readiness fix v2 and W1a applied, unstaged) at 243444ff4c3751aeb0bdd501a5eb4e780fb693d0 (tree bdd6e0f8), the gate's own pinned command. The author's tree was not edited.

## Break

A run's cancel and decision in a workspace are refused again (409, runs_not_in_workspace). In the scratch tree:

```diff
--- a/voc-datalake/lambda/api/agents_handler.py
+++ b/voc-datalake/lambda/api/agents_handler.py
@@ -956,1 +956,3 @@
-    run = _visible_run(agent_id, run_id, caller, context)
+    run = _visible_run(agent_id, run_id, caller, context)
+    if context is not None:
+        raise ConflictError('no run in a workspace', code='runs_not_in_workspace')
```

## Red

```
_ TestRunsInAnyWorkspace.test_a_runs_cancel_and_decision_act_in_the_workspaces_own_keys[cancel-None-running-cancelled] _
<scratch>/voc-datalake/lambda/api/test/test_agents_workspace.py:219: in test_a_runs_cancel_and_decision_act_in_the_workspaces_own_keys
    assert answered == 200
E   assert 409 == 200
FAILED <scratch>/voc-datalake/lambda/api/test/test_agents_workspace.py::TestRunsInAnyWorkspace::test_a_runs_cancel_and_decision_act_in_the_workspaces_own_keys[cancel-None-running-cancelled]
============================== 1 failed in 1.99s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_agents_workspace.py::TestRunsInAnyWorkspace::test_a_runs_cancel_and_decision_act_in_the_workspaces_own_keys[cancel-None-running-cancelled]
============================== 1 passed in 2.00s ===============================
```

```
============================== 1 passed in 1.94s ===============================
```

```
============================== 1 passed in 2.00s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.617.00 (a workspace's product agents run in it)'s rules, the one the break above breaks (a run's cancel and decision in a workspace are refused again (409, runs_not_in_workspace)).
- **real_path**: it drives the product's own code (agents_handler.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
