---
item: 7.617.00
test: voc-datalake/lambda/jobs/workspace_delete/test/test_plans_sweep.py::test_a_plan_row_written_after_its_sweep_is_found_by_the_verify_pass_and_deleted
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/workspace_delete/test/test_plans_sweep.py::test_a_plan_row_written_after_its_sweep_is_found_by_the_verify_pass_and_deleted
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (243444ff4 with every 7.617.00 hand-over through the 17:49 gap tests applied, unstaged) at 243444ff4c3751aeb0bdd501a5eb4e780fb693d0 (tree bdd6e0f8), the gate's own pinned command. The author's tree was not edited.

## Break

The hard delete's verify pass leaves the plans out, so a row written after the sweep stays. In the scratch tree:

```diff
--- a/voc-datalake/lambda/jobs/workspace_delete/handler.py
+++ b/voc-datalake/lambda/jobs/workspace_delete/handler.py
@@ -650,1 +650,1 @@
-    ('plans', lambda run, start: plans_left(run.ctx, start)),
+    # (no verify pass)
```

## Red

```
_ test_a_plan_row_written_after_its_sweep_is_found_by_the_verify_pass_and_deleted _
<scratch>/voc-datalake/lambda/jobs/workspace_delete/test/test_plans_sweep.py:142: in test_a_plan_row_written_after_its_sweep_is_found_by_the_verify_pass_and_deleted
    assert _rows_of(world, plan_id) == []
E   AssertionError: assert [{'pk': 'PLAN...ef855b9caaf'}] == []
E     
E     Left contains one more item: {'pk': 'PLAN#pl_6ef855b9caaf', 'sk': 'EVT#00000009', 'plan_id': 'pl_6ef855b9caaf'}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/jobs/workspace_delete/test/test_plans_sweep.py::test_a_plan_row_written_after_its_sweep_is_found_by_the_verify_pass_and_deleted
============================== 1 failed in 3.44s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/workspace_delete/test/test_plans_sweep.py::test_a_plan_row_written_after_its_sweep_is_found_by_the_verify_pass_and_deleted
============================== 1 passed in 4.31s ===============================
```

```
============================== 1 passed in 4.50s ===============================
```

```
============================== 1 passed in 4.51s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.617.00 (a workspace's product agents run in it)'s rules, the one the break above breaks (the hard delete's verify pass leaves the plans out, so a row written after the sweep stays).
- **real_path**: it drives the product's own code (handler.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
