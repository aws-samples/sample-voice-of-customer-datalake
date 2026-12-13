---
item: 7.581.00
test: voc-datalake/lambda/memory/test/test_freeze_skips.py::test_once_moved_retention_leaves_the_deployments_memories_and_sweeps_each_workspaces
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/memory/test/test_freeze_skips.py::test_once_moved_retention_leaves_the_deployments_memories_and_sweeps_each_workspaces
```

Run from the root of a scratch tree whose files were made equal to voc-lead's train 57 (0ed0a38e1, tree 11802946e), the
gate's own pinned command; pre-judged GO at bdcec3cc8 (voc-eval2's 02:17), judged again here.

## Break

Retention's skip line is put back to always name the freeze, even once moved. In the scratch tree:

```diff
--- a/voc-datalake/lambda/memory/retention/handler.py
+++ b/voc-datalake/lambda/memory/retention/handler.py
@@ -91,1 +91,1 @@
-            logger.info(f"The deployment's memories are left: {branch_closed_because(skip)}")
+            logger.info("The deployment's memories are left: the migration's freeze is set")  # voc-eval2 break
```

## Red

```
_ test_once_moved_retention_leaves_the_deployments_memories_and_sweeps_each_workspaces _
<scratch>/voc-datalake/lambda/memory/test/test_freeze_skips.py:191: in test_once_moved_retention_leaves_the_deployments_memories_and_sweeps_each_workspaces
    assert (metrics.add_metric.call_args_list, logger.info.call_args_list) == (
E   assert ([call(name='...eze is set")]) == ([call(name='...to default")])
E     
E     At index 1 diff: [call("The deployment's memories are left: the migration's freeze is set")] != [call("The deployment's memories are left: the deployment moved into default")]
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/memory/test/test_freeze_skips.py::test_once_moved_retention_leaves_the_deployments_memories_and_sweeps_each_workspaces
============================== 1 failed in 0.42s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/memory/test/test_freeze_skips.py::test_once_moved_retention_leaves_the_deployments_memories_and_sweeps_each_workspaces
============================== 1 passed in 0.43s ===============================
```

```
============================== 1 passed in 0.43s ===============================
```

```
============================== 1 passed in 0.39s ===============================
```

## Reasons

- **tests_item**: the test pins one of C1's rules, the one the break above breaks.
- **real_path**: it drives the product's own code (handler.py) with only its store, clock or clients faked
  by the test's own fakes (moto where it reads a table); what it asserts is that code's answer.
- **fails_on_break**: with the break above (C1's own change put back) it fails at its own assertion: The final tuple assert of (metric calls, logger.info calls) fails because the info call is the freeze wording.
- **not_tautology**: the expected values are the test's literals or the server's own constants; the break changes only
  the product lines above.
- **stable_3x**: three green runs alone on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree 87e705c5 at ad1817090 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
