---
item: 7.581.00
test: voc-datalake/lambda/jobs/adoption_rollup/test/test_adoption_rollup_freeze.py::test_a_mark_that_cannot_be_read_leaves_the_deployment_rolls_up_the_workspaces_then_fails
digest: 4f50f275b2d28faf05462892a1424bb2252c3405573d1fbfe12d786d8060ff70
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: 0ed0a38e1
tree: 11802946e7cd315e53cf9590c7c39af2622ad15f
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The route split's slice C1 (7.581.00, voc-mp-d's working 7.598.00; docs/multi-workspace.md (e4), "The scheduled jobs"): after the cut-over's mark, every scheduled job leaves the deployment's branch, not only while frozen (the ingestion ticks, Radar, the memory scanner and retention, the brief dispatch, the heartbeat, the adoption rollup), through `shared/migration_mark.deployment_branch_closed` (the freeze, then the mark, uncached; any mark row is moved; a failed read raises); each role reads the mark; the cost rollup reads the freeze alone and keeps writing `DEPLOYMENT#COST`; the heartbeat's default pass runs only in the workspace the mark names.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/adoption_rollup/test/test_adoption_rollup_freeze.py::test_a_mark_that_cannot_be_read_leaves_the_deployment_rolls_up_the_workspaces_then_fails
```

Run from the root of a scratch tree whose files were made equal to voc-lead's train 57 (0ed0a38e1, tree 11802946e), the
gate's own pinned command; pre-judged GO at bdcec3cc8 (voc-eval2's 02:17), judged again here.

## Break

A mark read that fails is read as open, using the freeze alone, so the deployment is rolled up and nothing fails. In the scratch tree:

```diff
--- a/voc-datalake/lambda/jobs/adoption_rollup/handler.py
+++ b/voc-datalake/lambda/jobs/adoption_rollup/handler.py
@@ -249,1 +249,4 @@
-        closed = deployment_branch_closed(rollup.workspaces, read_freeze=deployment_frozen)
+        try:  # voc-eval2 break
+            closed = deployment_branch_closed(rollup.workspaces, read_freeze=deployment_frozen)
+        except ClientError:  # voc-eval2 break
+            closed = 'frozen' if deployment_frozen(rollup.workspaces) else None  # voc-eval2 break
```

## Red

```
_ test_a_mark_that_cannot_be_read_leaves_the_deployment_rolls_up_the_workspaces_then_fails _
<scratch>/voc-datalake/lambda/jobs/adoption_rollup/test/test_adoption_rollup_freeze.py:56: in test_a_mark_that_cannot_be_read_leaves_the_deployment_rolls_up_the_workspaces_then_fails
    patch.object(handler, 'logger') as logger, pytest.raises(RollupIncomplete) as failed:
                                               ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   Failed: DID NOT RAISE RollupIncomplete
FAILED <scratch>/voc-datalake/lambda/jobs/adoption_rollup/test/test_adoption_rollup_freeze.py::test_a_mark_that_cannot_be_read_leaves_the_deployment_rolls_up_the_workspaces_then_fails
============================== 1 failed in 1.50s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/adoption_rollup/test/test_adoption_rollup_freeze.py::test_a_mark_that_cannot_be_read_leaves_the_deployment_rolls_up_the_workspaces_then_fails
============================== 1 passed in 1.38s ===============================
```

```
============================== 1 passed in 1.45s ===============================
```

```
============================== 1 passed in 1.32s ===============================
```

## Reasons

- **tests_item**: the test pins one of C1's rules, the one the break above breaks.
- **real_path**: it drives the product's own code (handler.py) with only its store, clock or clients faked
  by the test's own fakes (moto where it reads a table); what it asserts is that code's answer.
- **fails_on_break**: with the break above (a break of the rule) it fails at its own assertion: pytest.raises(RollupIncomplete) fails with DID NOT RAISE because the moto freeze is absent. In the freeze-failure test the fallback raises again, so it still fails as before.
- **not_tautology**: the expected values are the test's literals or the server's own constants; the break changes only
  the product lines above.
- **stable_3x**: three green runs alone on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
