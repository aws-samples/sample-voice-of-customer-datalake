---
item: 7.617.00
test: voc-datalake/lambda/jobs/workspace_export/test/test_plans.py::test_every_field_the_plans_writers_set_is_exported_or_left_out_by_a_decision
digest: 012259b7611f8cbfeacd72a6501a0b9cbef80af78686e8269f8cb3d21c2a28de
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/workspace_export/test/test_plans.py::test_every_field_the_plans_writers_set_is_exported_or_left_out_by_a_decision
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (243444ff4 with every 7.617.00 hand-over through W6b applied, unstaged) at 243444ff4c3751aeb0bdd501a5eb4e780fb693d0 (tree bdd6e0f8), the gate's own pinned command. The author's tree was not edited.

## Break

The export includes the approver's name (`approver_username`), a field left out by decision. In the scratch tree:

```diff
--- a/voc-datalake/lambda/jobs/workspace_export/plans.py
+++ b/voc-datalake/lambda/jobs/workspace_export/plans.py
@@ -45,1 +45,1 @@
-    'workspace_id', 'created_at', 'updated_at', 'started_at', 'finished_at', 'summary', 'model_calls', 'step_count',
+    'workspace_id', 'created_at', 'updated_at', 'started_at', 'finished_at', 'summary', 'model_calls', 'step_count', 'approver_username',
```

## Red

```
_ test_every_field_the_plans_writers_set_is_exported_or_left_out_by_a_decision _
<scratch>/voc-datalake/lambda/jobs/workspace_export/test/test_plans.py:111: in test_every_field_the_plans_writers_set_is_exported_or_left_out_by_a_decision
    assert fields - listed[kind] == set(plans.LEFT_OUT[kind]), kind
E   AssertionError: META
E   assert {'event_seq',... 'holds_slot'} == {'approver_us...dden_by', ...}
E     
E     Extra items in the right set:
E     'approver_username'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/jobs/workspace_export/test/test_plans.py::test_every_field_the_plans_writers_set_is_exported_or_left_out_by_a_decision
============================== 1 failed in 0.92s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/workspace_export/test/test_plans.py::test_every_field_the_plans_writers_set_is_exported_or_left_out_by_a_decision
============================== 1 passed in 0.87s ===============================
```

```
============================== 1 passed in 0.88s ===============================
```

```
============================== 1 passed in 0.96s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.617.00 (a workspace's product agents run in it)'s rules, the one the break above breaks (the export includes the approver's name (`approver_username`), a field left out by decision).
- **real_path**: it drives the product's own code (plans.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
