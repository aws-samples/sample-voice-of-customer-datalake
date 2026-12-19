---
item: 7.617.00
test: voc-datalake/lambda/jobs/workspace_delete/test/test_plans_sweep.py::test_a_registry_row_naming_another_workspaces_plan_or_one_naming_none_leaves_that_plan_whole_and_unread
digest: 491f0d49dbcd1ceb1f7c5bc748e83ca8a8989a6363649f0396e4f998b534392d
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/workspace_delete/test/test_plans_sweep.py::test_a_registry_row_naming_another_workspaces_plan_or_one_naming_none_leaves_that_plan_whole_and_unread
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (243444ff4 with every 7.617.00 hand-over through the 17:49 gap tests applied, unstaged) at 243444ff4c3751aeb0bdd501a5eb4e780fb693d0 (tree bdd6e0f8), the gate's own pinned command. The author's tree was not edited.

## Break

The check takes any plan its registry lists, whatever workspace its META names. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/plans_store.py
+++ b/voc-datalake/lambda/shared/plans_store.py
@@ -214,1 +214,1 @@
-    return meta is not None and bool(ws) and meta.get('workspace_id') == ws
+    return meta is not None
```

## Red

```
_ test_a_registry_row_naming_another_workspaces_plan_or_one_naming_none_leaves_that_plan_whole_and_unread _
<scratch>/voc-datalake/lambda/jobs/workspace_delete/test/test_plans_sweep.py:96: in test_a_registry_row_naming_another_workspaces_plan_or_one_naming_none_leaves_that_plan_whole_and_unread
    assert {plan_id: _dump(_rows_of(world, plan_id)) for plan_id in kept} == kept
E   assert {'pl_ecf792b1...703ce84e': []} == {'pl_ecf792b1...p_started"}']}
E     
E     Differing items:
E     {'pl_ecf792b113de': []} != {'pl_ecf792b113de': ['{"after": ["s1"], "index": "1", "kind": "write", "outputs": {}, "pack": "project", "pk": "PLAN#p...: "PLAN#pl_ecf792b113de", "plan_id": "pl_ecf792b113de", "seq": "2", "sk": "EVT#00000002", "summary": "step_started"}']}
E     {'pl_0897703ce84e': []} != {'pl_0897703ce84e': ['{"after": ["s1"], "index": "1", "kind": "write", "outputs": {}, "pack": "project", "pk": "PLAN#p...: "PLAN#pl_0897703ce84e", "plan_id": "pl_0897703ce84e", "seq": "2", "sk": "EVT#00000002", "summary": "step_started"}']}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/jobs/workspace_delete/test/test_plans_sweep.py::test_a_registry_row_naming_another_workspaces_plan_or_one_naming_none_leaves_that_plan_whole_and_unread
============================== 1 failed in 3.31s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/workspace_delete/test/test_plans_sweep.py::test_a_registry_row_naming_another_workspaces_plan_or_one_naming_none_leaves_that_plan_whole_and_unread
============================== 1 passed in 3.20s ===============================
```

```
============================== 1 passed in 3.33s ===============================
```

```
============================== 1 passed in 3.28s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.617.00 (a workspace's product agents run in it)'s rules, the one the break above breaks (the check takes any plan its registry lists, whatever workspace its META names).
- **real_path**: it drives the product's own code (plans_store.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
