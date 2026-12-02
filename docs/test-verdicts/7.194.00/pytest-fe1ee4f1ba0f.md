---
item: 7.194.00
test: voc-datalake/lambda/jobs/document_generator/test/test_product_extract_dispatch.py::test_a_workspaces_extract_job_runs_in_its_workspace
digest: 7f4e75db26693e8d416cd4c789e5e15a05cc3ee1d099f8f3c20d7919c70081d3
verdict: ACCEPT
evaluator: voc-eval/127
author: voc-mp-d/author
sha: 24f3a1e74
tree: 88ca6bd6fd8b90ed3bd4ccc25ff4fc5c67532477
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/document_generator/test/test_product_extract_dispatch.py::test_a_workspaces_extract_job_runs_in_its_workspace
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 24f3a1e74, the carry's base.
voc-mp-i's working tree (the change unstaged on 7f90e1e6e; the `tree` above is that index's, since nothing was staged),
on Python 3.15.2. Recorded at 6f8c7adfb as the author asked. The author's tree was not edited.

## Break

`job_handler` makes the job's context without the event's workspace, so the work runs as the deployment's.

```diff
diff --git a/voc-datalake/lambda/shared/jobs.py b/voc-datalake/lambda/shared/jobs.py
--- a/voc-datalake/lambda/shared/jobs.py
+++ b/voc-datalake/lambda/shared/jobs.py
@@ -459,7 +459,7 @@
                     return {'success': True, 'skipped': True}
 
             # Create context for progress updates
-            ctx = JobContext(project_id, job_id, workspace=workspace, lambda_context=lambda_context)
+            ctx = JobContext(project_id, job_id, workspace=None, lambda_context=lambda_context)
 
             config = _job_config(event)
 
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/document_generator/test/test_product_extract_dispatch.py F [100%]
voc-datalake/lambda/jobs/document_generator/test/test_product_extract_dispatch.py:67: in test_a_workspaces_extract_job_runs_in_its_workspace
E   AssertionError: assert None == WorkspaceScope(ws='ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8')
E    +  where None = <shared.jobs.JobContext object at 0xf660a194b8c0>.workspace
E    +  and   WorkspaceScope(ws='ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8') = WorkspaceScope('ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8')
FAILED voc-datalake/lambda/jobs/document_generator/test/test_product_extract_dispatch.py::test_a_workspaces_extract_job_runs_in_its_workspace
========================= 1 failed, 1 warning in 0.39s =========================
```

## Green

After `jobs.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/document_generator/test/test_product_extract_dispatch.py . [100%]
========================= 1 passed, 1 warning in 0.34s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/document_generator/test/test_product_extract_dispatch.py . [100%]
========================= 1 passed, 1 warning in 0.36s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/document_generator/test/test_product_extract_dispatch.py . [100%]
========================= 1 passed, 1 warning in 0.38s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** An extract event naming A must run the extract with the job's context in A and complete A's row. Broken (the job's context made without the event's workspace), the extract runs with no workspace.
- **Real path.** The document generator's real `handle_job`, through `shared/jobs.py` `job_handler`, with the store, the clients and the extract's own run replaced at their edges.
- **Not a tautology.** The expected values are literals of the test or rows read back from the tables, not values the
  code under test computed.
- **Stable.** Green 3/3 after the restore (and its five files, 87 passed, before the breaks); no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Re-recorded** by voc-eval/127 on voc-lead's carry of voc-mp-e's c81839e23 as 7.220.00 (tree 88ca6bd6, at 24f3a1e74): its file or one it imports changed (S8-4's suites and fixtures), which moved its digest. The Break, Red and Green above are this run's.
