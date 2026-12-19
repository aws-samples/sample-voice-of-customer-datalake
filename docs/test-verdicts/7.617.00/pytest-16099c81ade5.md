---
item: 7.617.00
test: voc-datalake/lambda/shared/test/test_agents_on.py::test_a_hard_delete_releases_its_own_workspaces_row_only
digest: c89ed3ab9b631e3976a0fbfeca13cdf97c826b713adb0723cc4f580ab8e49f49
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_agents_on.py::test_a_hard_delete_releases_its_own_workspaces_row_only
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (243444ff4 with every 7.617.00 hand-over through W1c v2 applied, unstaged) at 243444ff4c3751aeb0bdd501a5eb4e780fb693d0 (tree bdd6e0f8), the gate's own pinned command. The author's tree was not edited.

## Break

A workspace's hard delete releases the registry row whatever workspace it names (its condition always holds). In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/agents_on.py
+++ b/voc-datalake/lambda/shared/agents_on.py
@@ -97,1 +97,1 @@
-        table.delete_item(Key=registry_key(ws), ConditionExpression='workspace_id = :ws',
+        table.delete_item(Key=registry_key(ws), ConditionExpression='workspace_id = :ws OR attribute_exists(pk)',
```

## Red

```
___________ test_a_hard_delete_releases_its_own_workspaces_row_only ____________
<scratch>/voc-datalake/lambda/shared/test/test_agents_on.py:79: in test_a_hard_delete_releases_its_own_workspaces_row_only
    assert (agents_on.release(table, A), agents_on.release(table, A), agents_on.release(table, C)) == (True, False, False)
E   assert (True, False, True) == (True, False, False)
E     
E     At index 2 diff: True != False
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_agents_on.py::test_a_hard_delete_releases_its_own_workspaces_row_only
============================== 1 failed in 1.50s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_agents_on.py::test_a_hard_delete_releases_its_own_workspaces_row_only
============================== 1 passed in 1.48s ===============================
```

```
============================== 1 passed in 1.48s ===============================
```

```
============================== 1 passed in 1.45s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.617.00 (a workspace's product agents run in it)'s rules, the one the break above breaks (a workspace's hard delete releases the registry row whatever workspace it names (its condition always holds)).
- **real_path**: it drives the product's own code (agents_on.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
