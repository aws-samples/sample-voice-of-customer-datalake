---
item: 7.617.00
test: voc-datalake/lambda/shared/test/test_agents_store_workspace.py::TestTheRegistryOfWorkspacesWithAnAgentOn::test_an_update_turning_an_agent_on_registers_its_workspace_and_any_other_does_not
digest: 484108a7d9d94d30579fdd2266720105c7967bfbe131b9407f0a63e7dc9e3e09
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_agents_store_workspace.py::TestTheRegistryOfWorkspacesWithAnAgentOn::test_an_update_turning_an_agent_on_registers_its_workspace_and_any_other_does_not
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (243444ff4 with the readiness fix v2 and W1a applied, unstaged) at 243444ff4c3751aeb0bdd501a5eb4e780fb693d0 (tree bdd6e0f8), the gate's own pinned command. The author's tree was not edited.

## Break

An update turning a workspace's agent on never marks its workspace in the registry. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/agents_store.py
+++ b/voc-datalake/lambda/shared/agents_store.py
@@ -844,1 +844,1 @@
-    _mark_on(table, fields, workspace, iso(now))
+    pass
```

## Red

```
_ TestTheRegistryOfWorkspacesWithAnAgentOn.test_an_update_turning_an_agent_on_registers_its_workspace_and_any_other_does_not _
<scratch>/voc-datalake/lambda/shared/test/test_agents_store_workspace.py:399: in test_an_update_turning_an_agent_on_registers_its_workspace_and_any_other_does_not
    assert agents_on.listed(env.agents) == ([(WS_B, store.iso(NOW))], None)
E   AssertionError: assert ([], None) == ([('ws_01JC3Q...0:00')], None)
E     
E     At index 0 diff: [] != [('ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9', '2026-11-26T09:00:00+00:00')]
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_agents_store_workspace.py::TestTheRegistryOfWorkspacesWithAnAgentOn::test_an_update_turning_an_agent_on_registers_its_workspace_and_any_other_does_not
============================== 1 failed in 1.76s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_agents_store_workspace.py::TestTheRegistryOfWorkspacesWithAnAgentOn::test_an_update_turning_an_agent_on_registers_its_workspace_and_any_other_does_not
============================== 1 passed in 1.73s ===============================
```

```
============================== 1 passed in 1.72s ===============================
```

```
============================== 1 passed in 1.67s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.617.00 (a workspace's product agents run in it)'s rules, the one the break above breaks (an update turning a workspace's agent on never marks its workspace in the registry).
- **real_path**: it drives the product's own code (agents_store.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree 15c13dce at 0e0dec2a1a08758359667afb74b4ccca69b7b499 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
