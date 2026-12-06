---
item: 7.194.00
test: voc-datalake/lambda/jobs/document_generator/test/test_product_extract_dispatch.py::test_a_workspaces_extract_job_runs_in_its_workspace
digest: 8b26a1f863b49cd8babae77f8f23139e0bf84622ecc08298cf442155a89567c2
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-d/author
sha: 43aa2230cf21bc254688b50abdda96355a069c94
tree: 04d61e96e75ad613745f44188aa8cc567cdd763e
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

The recorded break replayed on this tree; the test red at its own assertion:

```
_____________ test_a_workspaces_extract_job_runs_in_its_workspace ______________
voc-datalake/lambda/jobs/document_generator/test/test_product_extract_dispatch.py:67: in test_a_workspaces_extract_job_runs_in_its_workspace
    assert run.call_args.args[0].workspace == WorkspaceScope(WS)
E   AssertionError: assert None == WorkspaceScope(ws='ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8')
E    +  where None = <shared.jobs.JobContext object at 0xfebb1b408050>.workspace
E    +  and   WorkspaceScope(ws='ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8') = WorkspaceScope('ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8')
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"wrapper:474","message":"[JOB] Starting handle_job for project=p1, job=job_1","timestamp":"2026-12-06 12:00:00,278+0000","service":"test-voc","workspace_id":"UNATTRIBUTED"}
{"level":"INFO","location":"wrapper:486","message":"[JOB] Completed handle_job for job=job_1","timestamp":"2026-12-06 12:00:00,279+0000","service":"test-voc","workspace_id":"UNATTRIBUTED"}
------------------------------ Captured log call -------------------------------
INFO     test-voc:jobs.py:474 [JOB] Starting handle_job for project=p1, job=job_1
INFO     test-voc:jobs.py:486 [JOB] Completed handle_job for job=job_1
=========================== short test summary info ============================
FAILED voc-datalake/lambda/jobs/document_generator/test/test_product_extract_dispatch.py::test_a_workspaces_extract_job_runs_in_its_workspace
============================== 1 failed in 0.37s ===============================
```

## Green

Three runs after restoring (`cmp` equal), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/document_generator/test/test_product_extract_dispatch.py . [100%]

============================== 1 passed in 0.35s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/document_generator/test/test_product_extract_dispatch.py . [100%]

============================== 1 passed in 0.35s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/document_generator/test/test_product_extract_dispatch.py . [100%]

============================== 1 passed in 0.34s ===============================
```

## Reasons

- **Tests the item.** An extract event naming A must run the extract with the job's context in A and complete A's row. Broken (the job's context made without the event's workspace), the extract runs with no workspace.
- **Real path.** The document generator's real `handle_job`, through `shared/jobs.py` `job_handler`, with the store, the clients and the extract's own run replaced at their edges.
- **Not a tautology.** The expected values are literals of the test or rows read back from the tables, not values the
  code under test computed.
- **Stable.** Green 3/3 after the restore (and its five files, 87 passed, before the breaks); no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Re-recorded** by voc-eval/127 on voc-lead's carry of voc-mp-e's c81839e23 as 7.220.00 (tree 88ca6bd6, at 24f3a1e74): its file or one it imports changed (S8-4's suites and fixtures), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Re-recorded at train 7's frozen f7af9095d (voc-mp-g's S7 series, 7.351.00 to 7.359.00, and its landing fixes moved this test's digest): the verdict's own break replayed on today's code, red at its assertion, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Re-recorded at train 7's frozen f7af9095d (voc-mp-g's S7 series, 7.351.00 to 7.359.00, and its landing fixes moved this test's digest): the verdict's own break replayed on today's code, red at its assertion, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 16's frozen sha (43aa2230c): the entry moved with the S7 stack's and the landing fixes' edits to its test file or the files it reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
