---
item: 7.617.00
test: voc-datalake/lambda/shared/test/test_agent_runs_scope.py::test_a_run_is_in_its_own_workspace_whichever_workspace_it_is[no-setting]
digest: e440018c1775472c209a193f95561fa80f270e4f06793448935bea110e5548aa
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_agent_runs_scope.py::test_a_run_is_in_its_own_workspace_whichever_workspace_it_is[no-setting]'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (243444ff4 with the readiness fix v2 and W1a applied, unstaged) at 243444ff4c3751aeb0bdd501a5eb4e780fb693d0 (tree bdd6e0f8), the gate's own pinned command. The author's tree was not edited.

## Break

A run's step is bound to the deployment's scope, not its own workspace. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/agent_runs_scope.py
+++ b/voc-datalake/lambda/shared/agent_runs_scope.py
@@ -51,1 +51,1 @@
-    return workspace
+    return None
```

## Red

```
___ test_a_run_is_in_its_own_workspace_whichever_workspace_it_is[no-setting] ___
<scratch>/voc-datalake/lambda/shared/test/test_agent_runs_scope.py:29: in test_a_run_is_in_its_own_workspace_whichever_workspace_it_is
    assert agent_runs_scope.run_scope(WorkspaceScope(ws)) == WorkspaceScope(ws)
E   AssertionError: assert None == WorkspaceScope(ws='ws_01JD8X6V3KQ0Z5R7T9W2M4N6PA')
E    +  where None = <function run_scope at 0xee4466db6cf0>(WorkspaceScope(ws='ws_01JD8X6V3KQ0Z5R7T9W2M4N6PA'))
E    +    where <function run_scope at 0xee4466db6cf0> = agent_runs_scope.run_scope
E    +    and   WorkspaceScope(ws='ws_01JD8X6V3KQ0Z5R7T9W2M4N6PA') = WorkspaceScope('ws_01JD8X6V3KQ0Z5R7T9W2M4N6PA')
E    +  and   WorkspaceScope(ws='ws_01JD8X6V3KQ0Z5R7T9W2M4N6PA') = WorkspaceScope('ws_01JD8X6V3KQ0Z5R7T9W2M4N6PA')
FAILED <scratch>/voc-datalake/lambda/shared/test/test_agent_runs_scope.py::test_a_run_is_in_its_own_workspace_whichever_workspace_it_is[no-setting]
============================== 1 failed in 1.22s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_agent_runs_scope.py::test_a_run_is_in_its_own_workspace_whichever_workspace_it_is[no-setting]
============================== 1 passed in 1.29s ===============================
```

```
============================== 1 passed in 1.18s ===============================
```

```
============================== 1 passed in 1.21s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.617.00 (a workspace's product agents run in it)'s rules, the one the break above breaks (a run's step is bound to the deployment's scope, not its own workspace).
- **real_path**: it drives the product's own code (agent_runs_scope.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
