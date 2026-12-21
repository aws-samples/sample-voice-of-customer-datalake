---
item: 7.194.00
test: voc-datalake/lambda/shared/test/test_product_extract.py::test_a_workspace_job_reads_its_own_workspaces_sources_only
digest: fed0a3a78640a44e3425ebc9900a846fb70bf17ee253bfca63b78cf92618f1e4
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: b737a8ada2cba6f5487fe5806c9c6a3db1b48354
tree: febaa49ff8b5a842676987f24417834e5cd11cc2
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A project's jobs and the Product tab's extract take their workspace (3h-S8, part 1), behind the projects seam: with `RESOLVE` on, a member's job list and a job's status read their workspace's rows, the extract starts its document-generator job there (its row, lock and counters the workspace's, its event naming the workspace), the worker runs the extract in the event's workspace and still refuses every other work of a workspace's job, and a workspace plan's project-job wait reads its workspace's job. With the seam off, as in every deployment until the flip, everything is the deployment's as before.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_product_extract.py::test_a_workspace_job_reads_its_own_workspaces_sources_only
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` was made equal to
voc-mp-i's working tree (the change unstaged on 7f90e1e6e; the `tree` above is that index's, since nothing was staged),
on Python 3.15.2. Recorded at 6f8c7adfb as the author asked. The author's tree was not edited.

## Break

`product_extract.run` extracts as the deployment's (`workspace=None`), not in the job's workspace.

```diff
diff --git a/voc-datalake/lambda/shared/product_extract.py b/voc-datalake/lambda/shared/product_extract.py
--- a/voc-datalake/lambda/shared/product_extract.py
+++ b/voc-datalake/lambda/shared/product_extract.py
@@ -560,7 +560,7 @@
     the job's scope's (``ctx.workspace``, the job event's: in a workspace since 3h-S8)."""
     workspace = ctx.workspace
     try:
-        return _extract(ctx, project_id, job_id, doc_config, clients, workspace=workspace)
+        return _extract(ctx, project_id, job_id, doc_config, clients, workspace=None)
     finally:
         lock_id = doc_config.get('lock_id')
         if isinstance(lock_id, str) and lock_id:
```

## Red

```
__________ test_a_workspace_job_reads_its_own_workspaces_sources_only __________
<scratch>/voc-datalake/lambda/shared/test/test_product_extract.py:99: in test_a_workspace_job_reads_its_own_workspaces_sources_only
    assert [row['pk'] for row in read.call_args.args[0]] == []
E   AssertionError: assert ['PROJECT#p1'] == []
E     
E     Left contains one more item: 'PROJECT#p1'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_product_extract.py::test_a_workspace_job_reads_its_own_workspaces_sources_only
============================== 1 failed in 1.87s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_product_extract.py::test_a_workspace_job_reads_its_own_workspaces_sources_only
============================== 1 passed in 1.83s ===============================
```

```
============================== 1 passed in 1.82s ===============================
```

```
============================== 1 passed in 1.80s ===============================
```

## Reasons

- **Tests the item.** A workspace job on a project with no ready source of its own must answer that none is ready and hand the source reader no row, even though the deployment holds a ready source of the same project id. Broken (`run` extracts as the deployment's), the deployment's source is handed to the reader and the model is asked.
- **Real path.** The real `product_extract.run` over a moto table and a recording S3, with the model call made to fail the test if reached.
- **Not a tautology.** The expected values are literals of the test or rows read back from the tables, not values the
  code under test computed.
- **Stable.** Green 3/3 after the restore (and its five files, 87 passed, before the breaks); no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.194.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree febaa49f at b737a8ada2cba6f5487fe5806c9c6a3db1b48354 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
