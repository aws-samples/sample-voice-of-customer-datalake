---
item: 7.581.00
test: voc-datalake/lambda/memory/test/test_freeze_skips.py::test_a_freeze_the_scanner_cannot_read_leaves_the_deployments_queues_the_workspaces_then_fails[freeze]
digest: cc34c336180fe7bfa141ec0faec4c72e21e5eded6cbb5bc4dedbd7d7aec40577
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: ad1817090
tree: 87e705c50b340f4664233ffac52dda7db33f68ae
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/memory/test/test_freeze_skips.py::test_a_freeze_the_scanner_cannot_read_leaves_the_deployments_queues_the_workspaces_then_fails[freeze]'
```

Run from the root of a scratch tree whose files were made equal to voc-lead's train 57 (0ed0a38e1, tree 11802946e), the
gate's own pinned command; pre-judged GO at bdcec3cc8 (voc-eval2's 02:17), judged again here.

## Break

The scanner's unread-read log is put back to naming the freeze only. In the scratch tree:

```diff
--- a/voc-datalake/lambda/memory/scanner/handler.py
+++ b/voc-datalake/lambda/memory/scanner/handler.py
@@ -235,2 +235,1 @@
-        logger.exception("The migration's freeze or the cut-over's mark could not be read; the deployment's sessions "
-                         'are left')
+        logger.exception("The migration's freeze could not be read; the deployment's sessions are left")  # voc-eval2 break
```

## Red

```
_ test_a_freeze_the_scanner_cannot_read_leaves_the_deployments_queues_the_workspaces_then_fails[freeze] _
<scratch>/voc-datalake/lambda/memory/test/test_freeze_skips.py:144: in test_a_freeze_the_scanner_cannot_read_leaves_the_deployments_queues_the_workspaces_then_fails
    logger.exception.assert_called_once_with(UNREAD_SESSIONS_LINE)
E   AssertionError: expected call not found.
E   Expected: exception("The migration's freeze or the cut-over's mark could not be read; the deployment's sessions are left")
E     Actual: exception("The migration's freeze could not be read; the deployment's sessions are left")
E   
E   pytest introspection follows:
E   
E   Args:
E   assert ('The migrati...ns are left',) == ('The migrati...ns are left',)
E     
E     At index 0 diff: "The migration's freeze could not be read; the deployment's sessions are left" != "The migration's freeze or the cut-over's mark could not be read; the deployment's sessions are left"
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/memory/test/test_freeze_skips.py::test_a_freeze_the_scanner_cannot_read_leaves_the_deployments_queues_the_workspaces_then_fails[freeze]
============================== 1 failed in 0.55s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/memory/test/test_freeze_skips.py::test_a_freeze_the_scanner_cannot_read_leaves_the_deployments_queues_the_workspaces_then_fails[freeze]
============================== 1 passed in 0.32s ===============================
```

```
============================== 1 passed in 0.32s ===============================
```

```
============================== 1 passed in 0.55s ===============================
```

## Reasons

- **tests_item**: the test pins one of C1's rules, the one the break above breaks.
- **real_path**: it drives the product's own code (handler.py) with only its store, clock or clients faked
  by the test's own fakes (moto where it reads a table); what it asserts is that code's answer.
- **fails_on_break**: with the break above (C1's own change put back) it fails at its own assertion: logger.exception.assert_called_once_with(UNREAD_SESSIONS_LINE) fails because the old wording is logged; the earlier checks pass.
- **not_tautology**: the expected values are the test's literals or the server's own constants; the break changes only
  the product lines above.
- **stable_3x**: three green runs alone on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree 87e705c5 at ad1817090 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
