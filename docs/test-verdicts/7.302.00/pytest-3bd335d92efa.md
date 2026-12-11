---
item: 7.302.00
test: voc-datalake/lambda/api/test/test_company_personas_jobs_workspace.py::test_with_the_seam_off_the_generate_is_the_deployments_librarys_job_whatever_the_header
digest: 0ab8bd7b4e82b72d98bb6b1c6cd37aef61f9a002d9b50646a91588338999a468
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-c/author
sha: 688a5a0a4
tree: a543effef35e2650fe5631fe1cc747d900fbf677
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The company persona library takes its workspace (3h-S3c part 4), behind the projects seam.
- The library's 8 routes (`COMPANY_PERSONA_ROUTES`: the list, generate, import, the jobs list and a job's status, a
  persona's edit, delete and note) act in the request's scope, as the projects API's middleware resolves it.
- In a workspace the library is its own container, `WS#{ws}#PROJECT#company_personas`. Every member reads it, and
  only that workspace's admin writes it (`require_library_admin`: `admin_bypass`, never the deployment's `admins`
  group, never a delegated credential). The deployment's library keeps the deployment's `admins`, as before.
- The library's avatar regenerate stays refused in a workspace, for 3h-S6.
- With the projects' switch off (`RESOLVE` off, as in production until the flip) the library is the deployment's
  whatever the request's `X-Workspace-Id`, exactly as before.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_company_personas_jobs_workspace.py::test_with_the_seam_off_the_generate_is_the_deployments_librarys_job_whatever_the_header
```

Every run below is this command, run from the root of a scratch tree checked out at bd21202f1 (the carry's base) whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carried staged tree (`diff -rq` empty). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

The library's routes resolve the request's workspace with the projects' switch off (switched on alone, ahead of the flip).

```diff
diff --git a/voc-datalake/lambda/api/projects_handler.py b/voc-datalake/lambda/api/projects_handler.py
--- a/voc-datalake/lambda/api/projects_handler.py
+++ b/voc-datalake/lambda/api/projects_handler.py
@@ -556,7 +556,12 @@
     key = (method, template)
     # A write resolves the membership from the table, never the warm cache; so does the picker (it answers addresses).
     fresh = (method not in ('GET', 'HEAD') and key not in _POSTED_READS) or key in _FRESH_READS
-    scope = project_request_scope.project_scope(raw_event, fresh=fresh)
+    saved = project_request_scope.RESOLVE
+    project_request_scope.RESOLVE = saved or key in COMPANY_PERSONA_ROUTES
+    try:
+        scope = project_request_scope.project_scope(raw_event, fresh=fresh)
+    finally:
+        project_request_scope.RESOLVE = saved
     if scope.workspace is None and project_request_scope.RESOLVE:
         raise ConflictError(project_request_scope.WORKSPACE_REQUIRED,
                             code=project_request_scope.WORKSPACE_REQUIRED_CODE)
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_company_personas_jobs_workspace.py F   [100%]
voc-datalake/lambda/api/test/test_company_personas_jobs_workspace.py:62: in test_with_the_seam_off_the_generate_is_the_deployments_librarys_job_whatever_the_header
E   AssertionError: {'success': False, 'error': 'Workspace not found'}
E   assert 404 in (200, 202)
FAILED voc-datalake/lambda/api/test/test_company_personas_jobs_workspace.py::test_with_the_seam_off_the_generate_is_the_deployments_librarys_job_whatever_the_header
========================= 1 failed, 1 warning in 1.09s =========================
```

## Green

After `projects_handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_company_personas_jobs_workspace.py .   [100%]
========================= 1 passed, 1 warning in 0.99s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_company_personas_jobs_workspace.py .   [100%]
========================= 1 passed, 1 warning in 0.98s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_company_personas_jobs_workspace.py .   [100%]
========================= 1 passed, 1 warning in 1.12s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **tests_item**: with the seam off the deployment's admin's generate naming B is the deployment's library's job (its row under `PROJECT#company_personas`, none under B's) and its event names no workspace.
- **real_path**: the projects API's generate route runs through its Powertools app and middleware over moto's projects, jobs and feedback tables, with the real start (`_start_persona_generation`, `_started_job`, `_job_event`); the seam's `RESOLVE` is set by the test. Only the generator's asynchronous invoke is recorded (the edge).
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected names, statuses, keys and calls are the test's literals (each library's persona names its scope) or rows read back from the tables, not values the API computed.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/api/test/` under the testpaths, with no skip mark.
- **Re-recorded** by voc-eval/228 on voc-lead's carry of the five (7.306.00 to 7.310.00) and its landing fixes (tree 447d95b6, at 1af767042): its file or one it imports changed (S12a-2a's 409 for a request naming no workspace, and the landing's suite fixes), which moved its digest. Its earlier break's lines moved (S12a-2a's check now sits between them), so it is on the same rule at the code's new place. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.302.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
