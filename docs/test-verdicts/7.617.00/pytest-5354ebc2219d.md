---
item: 7.617.00
test: voc-datalake/lambda/shared/test/test_agent_runs_scope.py::test_without_the_setting_no_workspace_is_the_engineering_agents_or_a_plans_wait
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_agent_runs_scope.py::test_without_the_setting_no_workspace_is_the_engineering_agents_or_a_plans_wait
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (243444ff4 with the readiness fix v2 and W1a applied, unstaged) at 243444ff4c3751aeb0bdd501a5eb4e780fb693d0 (tree bdd6e0f8), the gate's own pinned command. The author's tree was not edited.

## Break

`runs_in` takes every workspace as the engineering agents' scope. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/agent_runs_scope.py
+++ b/voc-datalake/lambda/shared/agent_runs_scope.py
@@ -29,1 +29,1 @@
-    return ENGINEERING_SCOPE != DEPLOYMENT_SCOPE and workspace.ws == ENGINEERING_SCOPE
+    return True
```

## Red

```
_ test_without_the_setting_no_workspace_is_the_engineering_agents_or_a_plans_wait _
<scratch>/voc-datalake/lambda/shared/test/test_agent_runs_scope.py:36: in test_without_the_setting_no_workspace_is_the_engineering_agents_or_a_plans_wait
    assert agent_runs_scope.runs_in(WorkspaceScope(ws)) is False
E   AssertionError: assert True is False
E    +  where True = <function runs_in at 0xf01cf7595380>(WorkspaceScope(ws='ws_01JD8X6V3KQ0Z5R7T9W2M4N6PA'))
E    +    where <function runs_in at 0xf01cf7595380> = agent_runs_scope.runs_in
E    +    and   WorkspaceScope(ws='ws_01JD8X6V3KQ0Z5R7T9W2M4N6PA') = WorkspaceScope('ws_01JD8X6V3KQ0Z5R7T9W2M4N6PA')
FAILED <scratch>/voc-datalake/lambda/shared/test/test_agent_runs_scope.py::test_without_the_setting_no_workspace_is_the_engineering_agents_or_a_plans_wait
============================== 1 failed in 1.37s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_agent_runs_scope.py::test_without_the_setting_no_workspace_is_the_engineering_agents_or_a_plans_wait
============================== 1 passed in 1.30s ===============================
```

```
============================== 1 passed in 1.21s ===============================
```

```
============================== 1 passed in 1.21s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.617.00 (a workspace's product agents run in it)'s rules, the one the break above breaks (`runs_in` takes every workspace as the engineering agents' scope).
- **real_path**: it drives the product's own code (agent_runs_scope.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
