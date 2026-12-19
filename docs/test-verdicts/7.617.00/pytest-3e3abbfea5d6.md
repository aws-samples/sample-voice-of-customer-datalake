---
item: 7.617.00
test: voc-datalake/lambda/jobs/workspace_export/test/test_plans.py::test_until_the_backfill_has_run_the_manifest_says_plans_may_be_missing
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/workspace_export/test/test_plans.py::test_until_the_backfill_has_run_the_manifest_says_plans_may_be_missing
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (243444ff4 with every 7.617.00 hand-over through W6b applied, unstaged) at 243444ff4c3751aeb0bdd501a5eb4e780fb693d0 (tree bdd6e0f8), the gate's own pinned command. The author's tree was not edited.

## Break

The manifest no longer says plans may be missing while the backfill has not run. In the scratch tree:

```diff
--- a/voc-datalake/lambda/jobs/workspace_export/entities.py
+++ b/voc-datalake/lambda/jobs/workspace_export/entities.py
@@ -805,1 +805,1 @@
-        section['backfill_note'] = PLANS_BACKFILL_PENDING
+        pass
```

## Red

```
____ test_until_the_backfill_has_run_the_manifest_says_plans_may_be_missing ____
<scratch>/voc-datalake/lambda/jobs/workspace_export/test/test_plans.py:139: in test_until_the_backfill_has_run_the_manifest_says_plans_may_be_missing
    assert (manifest['plans']['backfill_pending'], manifest['plans']['backfill_note']) == (
                                                   ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   KeyError: 'backfill_note'
FAILED <scratch>/voc-datalake/lambda/jobs/workspace_export/test/test_plans.py::test_until_the_backfill_has_run_the_manifest_says_plans_may_be_missing
============================== 1 failed in 1.06s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/workspace_export/test/test_plans.py::test_until_the_backfill_has_run_the_manifest_says_plans_may_be_missing
============================== 1 passed in 1.00s ===============================
```

```
============================== 1 passed in 1.06s ===============================
```

```
============================== 1 passed in 0.99s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.617.00 (a workspace's product agents run in it)'s rules, the one the break above breaks (the manifest no longer says plans may be missing while the backfill has not run).
- **real_path**: it drives the product's own code (entities.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
