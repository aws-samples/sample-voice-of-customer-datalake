---
item: 7.617.00
test: voc-datalake/lambda/shared/test/test_agents_store_workspace.py::TestTheRegistryOfWorkspacesWithAnAgentOn::test_the_deployments_agents_register_nothing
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_agents_store_workspace.py::TestTheRegistryOfWorkspacesWithAnAgentOn::test_the_deployments_agents_register_nothing
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (243444ff4 with the readiness fix v2 and W1a applied, unstaged) at 243444ff4c3751aeb0bdd501a5eb4e780fb693d0 (tree bdd6e0f8), the gate's own pinned command. The author's tree was not edited.

## Break

The deployment's agents turned on are marked in the registry too. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/agents_store.py
+++ b/voc-datalake/lambda/shared/agents_store.py
@@ -794,4 +794,4 @@
-    if workspace is None or fields.get('enabled') is not True:
-        return
-    try:
-        agents_on.mark_on(table, workspace.ws, stamp)
+    if fields.get('enabled') is not True:
+        return
+    try:
+        agents_on.mark_on(table, workspace.ws if workspace else 'ws_' + '0' * 26, stamp)
```

## Red

```
_ TestTheRegistryOfWorkspacesWithAnAgentOn.test_the_deployments_agents_register_nothing _
<scratch>/voc-datalake/lambda/shared/test/test_agents_store_workspace.py:440: in test_the_deployments_agents_register_nothing
    assert agents_on.listed(env.agents) == ([], None)
E   AssertionError: assert ([('ws_000000...0:00')], None) == ([], None)
E     
E     At index 0 diff: [('ws_00000000000000000000000000', '2026-11-26T09:00:00+00:00')] != []
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_agents_store_workspace.py::TestTheRegistryOfWorkspacesWithAnAgentOn::test_the_deployments_agents_register_nothing
============================== 1 failed in 1.67s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_agents_store_workspace.py::TestTheRegistryOfWorkspacesWithAnAgentOn::test_the_deployments_agents_register_nothing
============================== 1 passed in 1.62s ===============================
```

```
============================== 1 passed in 1.64s ===============================
```

```
============================== 1 passed in 1.66s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.617.00 (a workspace's product agents run in it)'s rules, the one the break above breaks (the deployment's agents turned on are marked in the registry too).
- **real_path**: it drives the product's own code (agents_store.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree 15c13dce at 0e0dec2a1a08758359667afb74b4ccca69b7b499 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
