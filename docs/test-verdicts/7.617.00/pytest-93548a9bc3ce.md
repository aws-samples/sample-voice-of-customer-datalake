---
item: 7.617.00
test: voc-datalake/lambda/jobs/workspace_delete/test/test_plans_sweep.py::test_meta_goes_after_every_step_and_journal_row_of_its_plan_across_pages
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/workspace_delete/test/test_plans_sweep.py::test_meta_goes_after_every_step_and_journal_row_of_its_plan_across_pages
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (243444ff4 with every 7.617.00 hand-over through the 17:49 gap tests applied, unstaged) at 243444ff4c3751aeb0bdd501a5eb4e780fb693d0 (tree bdd6e0f8), the gate's own pinned command. The author's tree was not edited.

## Break

A plan's `META` is deleted with its first page of rows, before the rest of its steps and journal. In the scratch tree:

```diff
--- a/voc-datalake/lambda/jobs/workspace_delete/sweeps.py
+++ b/voc-datalake/lambda/jobs/workspace_delete/sweeps.py
@@ -1900,1 +1900,1 @@
-    rows = [{**key(row, TABLE_KEY), _PLAN_PART: 'plan'} for row in items(page) if row.get('sk') != META_SK]
+    rows = [{**key(row, TABLE_KEY), _PLAN_PART: 'plan'} for row in items(page)]
```

## Red

```
___ test_meta_goes_after_every_step_and_journal_row_of_its_plan_across_pages ___
<scratch>/voc-datalake/lambda/jobs/workspace_delete/test/test_plans_sweep.py:174: in test_meta_goes_after_every_step_and_journal_row_of_its_plan_across_pages
    assert 'META' not in deleted[meta_at + 1:]
E   AssertionError: assert 'META' not in ['STEP#s1', 'STEP#s2', 'META']
FAILED <scratch>/voc-datalake/lambda/jobs/workspace_delete/test/test_plans_sweep.py::test_meta_goes_after_every_step_and_journal_row_of_its_plan_across_pages
============================== 1 failed in 3.94s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/workspace_delete/test/test_plans_sweep.py::test_meta_goes_after_every_step_and_journal_row_of_its_plan_across_pages
============================== 1 passed in 4.63s ===============================
```

```
============================== 1 passed in 4.57s ===============================
```

```
============================== 1 passed in 4.05s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.617.00 (a workspace's product agents run in it)'s rules, the one the break above breaks (a plan's `META` is deleted with its first page of rows, before the rest of its steps and journal).
- **real_path**: it drives the product's own code (sweeps.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion or expectation fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
