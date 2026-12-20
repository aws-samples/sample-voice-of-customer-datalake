---
item: 7.617.00
test: voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py::TestATickWithoutTheSetting::test_wakes_the_deployments_agent_on_its_reviews_and_a_workspaces_on_its_own
digest: 77361ed68b4d48e961ca831137c80beabd08c53af715ebaeeeecd303bd62776e
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g
sha: 0e0dec2a1a08758359667afb74b4ccca69b7b499
tree: 15c13dce748602ac6a6f483aafdfccd747c4875f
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py::TestATickWithoutTheSetting::test_wakes_the_deployments_agent_on_its_reviews_and_a_workspaces_on_its_own
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (243444ff4 with the readiness fix v2 and W1a applied, unstaged) at 243444ff4c3751aeb0bdd501a5eb4e780fb693d0 (tree bdd6e0f8), the gate's own pinned command. The author's tree was not edited.

## Break

The heartbeat never walks the registry of workspaces with an agent on. In the scratch tree:

```diff
--- a/voc-datalake/lambda/agents/heartbeat/handler.py
+++ b/voc-datalake/lambda/agents/heartbeat/handler.py
@@ -641,1 +641,1 @@
-    _walk_registry(table, context, now, outcomes, walked=default)
+    pass
```

## Red

```
_ TestATickWithoutTheSetting.test_wakes_the_deployments_agent_on_its_reviews_and_a_workspaces_on_its_own _
<scratch>/voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py:267: in test_wakes_the_deployments_agent_on_its_reviews_and_a_workspaces_on_its_own
    assert (summary['started'], summary['outcomes']) == (1, {'started': 1, 'not_due': 1}), summary
E   AssertionError: {'evaluated': 1, 'started': 1, 'outcomes': {'started': 1}}
E   assert (1, {'started': 1}) == (1, {'started...'not_due': 1})
E     
E     At index 1 diff: {'started': 1} != {'started': 1, 'not_due': 1}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py::TestATickWithoutTheSetting::test_wakes_the_deployments_agent_on_its_reviews_and_a_workspaces_on_its_own
============================== 1 failed in 1.68s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py::TestATickWithoutTheSetting::test_wakes_the_deployments_agent_on_its_reviews_and_a_workspaces_on_its_own
============================== 1 passed in 1.74s ===============================
```

```
============================== 1 passed in 1.66s ===============================
```

```
============================== 1 passed in 1.65s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.617.00 (a workspace's product agents run in it)'s rules, the one the break above breaks (the heartbeat never walks the registry of workspaces with an agent on).
- **real_path**: it drives the product's own code (handler.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree 15c13dce at 0e0dec2a1a08758359667afb74b4ccca69b7b499 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
