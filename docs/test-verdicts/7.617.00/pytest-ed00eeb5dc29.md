---
item: 7.617.00
test: voc-datalake/lambda/shared/test/test_plans_store_workspace.py::test_a_plan_approved_in_a_workspace_is_listed_in_its_registry
digest: 8ab448f359c5b90bc75f21bbea515aec227a1f3bf2b0d6faa0893ed5e6fe7f5f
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_plans_store_workspace.py::test_a_plan_approved_in_a_workspace_is_listed_in_its_registry
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (243444ff4 with every 7.617.00 hand-over through the 17:49 gap tests applied, unstaged) at 243444ff4c3751aeb0bdd501a5eb4e780fb693d0 (tree bdd6e0f8), the gate's own pinned command. The author's tree was not edited.

## Break

A plan approved in a workspace is put with no row in its workspace's agents registry. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/plans_store.py
+++ b/voc-datalake/lambda/shared/plans_store.py
@@ -260,2 +260,1 @@
-    if approval_workspace:
-        rows.append(registry_row(approval_workspace, plan_id, stamp))
+    pass
```

## Red

```
________ test_a_plan_approved_in_a_workspace_is_listed_in_its_registry _________
<scratch>/voc-datalake/lambda/shared/test/test_plans_store_workspace.py:44: in test_a_plan_approved_in_a_workspace_is_listed_in_its_registry
    assert _registry(table) == [{'pk': REGISTRY, 'sk': f'PLAN#{meta["plan_id"]}', 'plan_id': meta['plan_id'],
E   AssertionError: assert [] == [{'pk': 'WS#w...00:00+00:00'}]
E     
E     Right contains one more item: {'pk': 'WS#ws_01JCACME0000000000000000A1#AGENT_REGISTRY', 'sk': 'PLAN#pl_5e87b1284308', 'plan_id': 'pl_5e87b1284308', 'created_at': '2026-12-19T15:00:00+00:00'}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_plans_store_workspace.py::test_a_plan_approved_in_a_workspace_is_listed_in_its_registry
============================== 1 failed in 1.72s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_plans_store_workspace.py::test_a_plan_approved_in_a_workspace_is_listed_in_its_registry
============================== 1 passed in 1.63s ===============================
```

```
============================== 1 passed in 1.73s ===============================
```

```
============================== 1 passed in 1.71s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.617.00 (a workspace's product agents run in it)'s rules, the one the break above breaks (a plan approved in a workspace is put with no row in its workspace's agents registry).
- **real_path**: it drives the product's own code (plans_store.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
