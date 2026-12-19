---
item: 7.617.00
test: voc-datalake/lambda/shared/test/test_plans_registry_backfill.py::test_a_malformed_workspace_id_is_left_and_counted
digest: 15cfe6625e06cfdfdc775964b89fc92d8c772215bde79974cab8573a26158ff7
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_plans_registry_backfill.py::test_a_malformed_workspace_id_is_left_and_counted
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (243444ff4 with every 7.617.00 hand-over through W6b applied, unstaged) at 243444ff4c3751aeb0bdd501a5eb4e780fb693d0 (tree bdd6e0f8), the gate's own pinned command. The author's tree was not edited.

## Break

The backfill lists a plan whose `workspace_id` is not a workspace id. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/plans_registry_backfill.py
+++ b/voc-datalake/scripts/workspaces/plans_registry_backfill.py
@@ -96,1 +96,1 @@
-        if not (isinstance(ws, str) and is_workspace_id(ws) and is_plan_id(plan_id)):
+        if not isinstance(ws, str):
```

## Red

```
______________ test_a_malformed_workspace_id_is_left_and_counted _______________
<scratch>/voc-datalake/lambda/shared/test/test_plans_registry_backfill.py:129: in test_a_malformed_workspace_id_is_left_and_counted
    report = command.run(table, apply=True, now=NOW)
             ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
<scratch>/voc-datalake/scripts/workspaces/plans_registry_backfill.py:102: in run
    if _put(table, plans_store.registry_row(ws, plan_id, now.isoformat())):
                   ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
<scratch>/voc-datalake/lambda/shared/plans_store.py:205: in registry_row
    scope = scope_from_message({WORKSPACE_FIELD: approval_workspace})
            ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
<scratch>/voc-datalake/lambda/shared/ws_repo.py:358: in scope_from_message
    return WorkspaceScope(value)
           ^^^^^^^^^^^^^^^^^^^^^
<string>:4: in __init__
    ???
<scratch>/voc-datalake/lambda/shared/ws_repo.py:311: in __post_init__
    raise ValueError('not a workspace id')
E   ValueError: not a workspace id
FAILED <scratch>/voc-datalake/lambda/shared/test/test_plans_registry_backfill.py::test_a_malformed_workspace_id_is_left_and_counted
============================== 1 failed in 1.79s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_plans_registry_backfill.py::test_a_malformed_workspace_id_is_left_and_counted
============================== 1 passed in 1.71s ===============================
```

```
============================== 1 passed in 1.65s ===============================
```

```
============================== 1 passed in 1.62s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.617.00 (a workspace's product agents run in it)'s rules, the one the break above breaks (the backfill lists a plan whose `workspace_id` is not a workspace id).
- **real_path**: it drives the product's own code (plans_registry_backfill.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
