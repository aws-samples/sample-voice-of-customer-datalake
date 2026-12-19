---
item: 7.617.00
test: voc-datalake/lambda/agents/test/test_state_machine_run_scope.py::TestTheEngineeringScopesWorkspace::test_another_workspaces_run_is_bound_to_its_own_never_the_engineering_scopes
digest: e387bcde39016b3770d0d2520c2d316635e9f4be36f93c5dd1451d43076a2dc7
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/agents/test/test_state_machine_run_scope.py::TestTheEngineeringScopesWorkspace::test_another_workspaces_run_is_bound_to_its_own_never_the_engineering_scopes
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (243444ff4 with the readiness fix v2 and W1a applied, unstaged) at 243444ff4c3751aeb0bdd501a5eb4e780fb693d0 (tree bdd6e0f8), the gate's own pinned command. The author's tree was not edited.

## Break

A run's step is bound to the engineering scope's workspace, not its own. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/agent_runs_scope.py
+++ b/voc-datalake/lambda/shared/agent_runs_scope.py
@@ -51,1 +51,1 @@
-    return workspace
+    return runs_workspace() if workspace is not None else None
```

## Red

```
_ TestTheEngineeringScopesWorkspace.test_another_workspaces_run_is_bound_to_its_own_never_the_engineering_scopes _
<scratch>/voc-datalake/lambda/agents/test/test_state_machine_run_scope.py:208: in test_another_workspaces_run_is_bound_to_its_own_never_the_engineering_scopes
    assert store.mock_calls == [call.bind_scope(WorkspaceScope(OTHER_WS))]
E   AssertionError: assert [call.bind_sc...Y4A5B6C7D8'))] == [call.bind_sc...Y4A5B6C7D9'))]
E     
E     At index 0 diff: call.bind_scope(WorkspaceScope(ws='ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8')) != call.bind_scope(WorkspaceScope(ws='ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9'))
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/agents/test/test_state_machine_run_scope.py::TestTheEngineeringScopesWorkspace::test_another_workspaces_run_is_bound_to_its_own_never_the_engineering_scopes
============================== 1 failed in 0.70s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/agents/test/test_state_machine_run_scope.py::TestTheEngineeringScopesWorkspace::test_another_workspaces_run_is_bound_to_its_own_never_the_engineering_scopes
============================== 1 passed in 0.67s ===============================
```

```
============================== 1 passed in 0.67s ===============================
```

```
============================== 1 passed in 0.72s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.617.00 (a workspace's product agents run in it)'s rules, the one the break above breaks (a run's step is bound to the engineering scope's workspace, not its own).
- **real_path**: it drives the product's own code (agent_runs_scope.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
