---
item: 7.617.00
test: voc-datalake/lambda/shared/test/test_plans_store_workspace.py::test_a_plan_approved_outside_a_workspace_is_listed_in_no_registry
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_plans_store_workspace.py::test_a_plan_approved_outside_a_workspace_is_listed_in_no_registry
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (243444ff4 with every 7.617.00 hand-over through the 17:49 gap tests applied, unstaged) at 243444ff4c3751aeb0bdd501a5eb4e780fb693d0 (tree bdd6e0f8), the gate's own pinned command. The author's tree was not edited.

## Break

A plan approved outside any workspace is listed in a workspace's registry too. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/plans_store.py
+++ b/voc-datalake/lambda/shared/plans_store.py
@@ -260,2 +260,1 @@
-    if approval_workspace:
-        rows.append(registry_row(approval_workspace, plan_id, stamp))
+    rows.append(registry_row(approval_workspace or 'ws_' + '0' * 26, plan_id, stamp))
```

## Red

```
______ test_a_plan_approved_outside_a_workspace_is_listed_in_no_registry _______
<scratch>/voc-datalake/lambda/shared/test/test_plans_store_workspace.py:50: in test_a_plan_approved_outside_a_workspace_is_listed_in_no_registry
    assert [row for row in _all_rows(table) if 'AGENT_REGISTRY' in row['pk']] == []
E   AssertionError: assert [{'pk': 'WS#w...00:00+00:00'}] == []
E     
E     Left contains one more item: {'pk': 'WS#ws_00000000000000000000000000#AGENT_REGISTRY', 'sk': 'PLAN#pl_4e597fc4c054', 'plan_id': 'pl_4e597fc4c054', 'created_at': '2026-12-19T15:00:00+00:00'}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_plans_store_workspace.py::test_a_plan_approved_outside_a_workspace_is_listed_in_no_registry
============================== 1 failed in 1.72s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_plans_store_workspace.py::test_a_plan_approved_outside_a_workspace_is_listed_in_no_registry
============================== 1 passed in 1.66s ===============================
```

```
============================== 1 passed in 1.64s ===============================
```

```
============================== 1 passed in 1.76s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.617.00 (a workspace's product agents run in it)'s rules, the one the break above breaks (a plan approved outside any workspace is listed in a workspace's registry too).
- **real_path**: it drives the product's own code (plans_store.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
