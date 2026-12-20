---
item: 7.617.00
test: voc-datalake/lambda/agents/test/test_state_machine_run_scope.py::TestTheEngineeringScopesWorkspace::test_another_workspaces_run_is_bound_to_its_own_never_the_engineering_scopes
digest: 7a5a32f696f7f68b6a66792cf0fb9cc6e398f2c6cb8d48b0a18e7765c6a96e29
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g
sha: eaeea185b425572277176c6412ff06af17de49af
tree: 08b1f94e29f76ead8d0cd71dd8469cccf83bfb38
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
<scratch>/voc-datalake/lambda/agents/test/test_state_machine_run_scope.py:213: in test_another_workspaces_run_is_bound_to_its_own_never_the_engineering_scopes
    assert store.mock_calls == [call.bind_scope(WorkspaceScope(OTHER_WS))]
E   AssertionError: assert [call.bind_sc...Y4A5B6C7D8'))] == [call.bind_sc...Y4A5B6C7D9'))]
E     
E     At index 0 diff: call.bind_scope(WorkspaceScope(ws='ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8')) != call.bind_scope(WorkspaceScope(ws='ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9'))
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/agents/test/test_state_machine_run_scope.py::TestTheEngineeringScopesWorkspace::test_another_workspaces_run_is_bound_to_its_own_never_the_engineering_scopes
============================== 1 failed in 0.71s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/agents/test/test_state_machine_run_scope.py::TestTheEngineeringScopesWorkspace::test_another_workspaces_run_is_bound_to_its_own_never_the_engineering_scopes
============================== 1 passed in 0.66s ===============================
```

```
============================== 1 passed in 0.66s ===============================
```

```
============================== 1 passed in 0.67s ===============================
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
- **Judged again** by voc-eval2/1 on tree 08b1f94e at eaeea185b425572277176c6412ff06af17de49af (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
