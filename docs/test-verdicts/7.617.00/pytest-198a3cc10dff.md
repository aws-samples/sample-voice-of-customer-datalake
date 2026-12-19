---
item: 7.617.00
test: voc-datalake/lambda/shared/test/test_plans_registry_backfill.py::test_a_registry_row_already_there_with_other_attributes_stays_byte_for_byte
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_plans_registry_backfill.py::test_a_registry_row_already_there_with_other_attributes_stays_byte_for_byte
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (243444ff4 with every 7.617.00 hand-over through W6b applied, unstaged) at 243444ff4c3751aeb0bdd501a5eb4e780fb693d0 (tree bdd6e0f8), the gate's own pinned command. The author's tree was not edited.

## Break

The backfill's puts are not create-only: a row already there is written over. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/plans_registry_backfill.py
+++ b/voc-datalake/scripts/workspaces/plans_registry_backfill.py
@@ -79,1 +79,1 @@
-        table.put_item(Item=row, ConditionExpression='attribute_not_exists(pk)')
+        table.put_item(Item=row)
```

## Red

```
_ test_a_registry_row_already_there_with_other_attributes_stays_byte_for_byte __
<scratch>/voc-datalake/lambda/shared/test/test_plans_registry_backfill.py:94: in test_a_registry_row_already_there_with_other_attributes_stays_byte_for_byte
    assert (report.listed, report.already) == (0, 1)
E   assert (1, 0) == (0, 1)
E     
E     At index 0 diff: 1 != 0
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_plans_registry_backfill.py::test_a_registry_row_already_there_with_other_attributes_stays_byte_for_byte
============================== 1 failed in 1.67s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_plans_registry_backfill.py::test_a_registry_row_already_there_with_other_attributes_stays_byte_for_byte
============================== 1 passed in 1.67s ===============================
```

```
============================== 1 passed in 1.69s ===============================
```

```
============================== 1 passed in 1.66s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.617.00 (a workspace's product agents run in it)'s rules, the one the break above breaks (the backfill's puts are not create-only: a row already there is written over).
- **real_path**: it drives the product's own code (plans_registry_backfill.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
