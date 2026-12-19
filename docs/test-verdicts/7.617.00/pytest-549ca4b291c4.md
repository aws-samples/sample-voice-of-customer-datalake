---
item: 7.617.00
test: voc-datalake/lambda/api/test/test_agents_workspace.py::TestRunsInAnyWorkspace::test_an_agent_created_on_registers_its_workspace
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_agents_workspace.py::TestRunsInAnyWorkspace::test_an_agent_created_on_registers_its_workspace
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (243444ff4 with the readiness fix v2 and W1a applied, unstaged) at 243444ff4c3751aeb0bdd501a5eb4e780fb693d0 (tree bdd6e0f8), the gate's own pinned command. The author's tree was not edited.

## Break

Creating an agent turned on in a workspace never marks its workspace in the registry. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/agents_store.py
+++ b/voc-datalake/lambda/shared/agents_store.py
@@ -808,1 +808,1 @@
-    _mark_on(table, fields, workspace, stamp)
+    pass
```

## Red

```
___ TestRunsInAnyWorkspace.test_an_agent_created_on_registers_its_workspace ____
<scratch>/voc-datalake/lambda/api/test/test_agents_workspace.py:200: in test_an_agent_created_on_registers_its_workspace
    assert [ws for ws, _since in agents_on.listed(env.agents)[0]] == [WS_A]
E   AssertionError: assert [] == ['ws_01JC3Q8Z...X2Y4A5B6C7D8']
E     
E     Right contains one more item: 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_agents_workspace.py::TestRunsInAnyWorkspace::test_an_agent_created_on_registers_its_workspace
============================== 1 failed in 1.97s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_agents_workspace.py::TestRunsInAnyWorkspace::test_an_agent_created_on_registers_its_workspace
============================== 1 passed in 1.93s ===============================
```

```
============================== 1 passed in 1.94s ===============================
```

```
============================== 1 passed in 1.97s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.617.00 (a workspace's product agents run in it)'s rules, the one the break above breaks (creating an agent turned on in a workspace never marks its workspace in the registry).
- **real_path**: it drives the product's own code (agents_store.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
