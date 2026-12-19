---
item: 7.617.00
test: voc-datalake/lambda/jobs/workspace_export/test/test_agents.py::test_a_plan_row_in_the_registry_is_the_plans_entitys_never_a_skipped_row
digest: d2261fd0c05c1c15c2996b1271db6b2d2d362cf473c38d55c79fcbccc63ab50a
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/workspace_export/test/test_agents.py::test_a_plan_row_in_the_registry_is_the_plans_entitys_never_a_skipped_row
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (243444ff4 with every 7.617.00 hand-over through the 17:49 gap tests applied, unstaged) at 243444ff4c3751aeb0bdd501a5eb4e780fb693d0 (tree bdd6e0f8), the gate's own pinned command. The author's tree was not edited.

## Break

The agents export counts a plan's registry row as a skipped row. In the scratch tree:

```diff
--- a/voc-datalake/lambda/jobs/workspace_export/agents.py
+++ b/voc-datalake/lambda/jobs/workspace_export/agents.py
@@ -198,1 +198,1 @@
-        skipped = len(items(page)) - len(listed) - plans
+        skipped = len(items(page)) - len(listed)
```

## Red

```
___ test_a_plan_row_in_the_registry_is_the_plans_entitys_never_a_skipped_row ___
<scratch>/voc-datalake/lambda/jobs/workspace_export/test/test_agents.py:108: in test_a_plan_row_in_the_registry_is_the_plans_entitys_never_a_skipped_row
    assert manifest['agents']['registry_rows_skipped'] == 1   # (LATER#thing alone)
    ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   assert 2 == 1
FAILED <scratch>/voc-datalake/lambda/jobs/workspace_export/test/test_agents.py::test_a_plan_row_in_the_registry_is_the_plans_entitys_never_a_skipped_row
============================== 1 failed in 1.16s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/workspace_export/test/test_agents.py::test_a_plan_row_in_the_registry_is_the_plans_entitys_never_a_skipped_row
============================== 1 passed in 1.01s ===============================
```

```
============================== 1 passed in 1.01s ===============================
```

```
============================== 1 passed in 0.98s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.617.00 (a workspace's product agents run in it)'s rules, the one the break above breaks (the agents export counts a plan's registry row as a skipped row).
- **real_path**: it drives the product's own code (agents.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion or expectation fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
