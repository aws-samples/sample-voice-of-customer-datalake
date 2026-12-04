---
item: 7.302.00
test: voc-datalake/lambda/api/test/test_company_personas_jobs_workspace.py::test_with_the_seam_off_the_generate_is_the_deployments_librarys_job_whatever_the_header
digest: f237b44c044ed683f8f0089486488830caca71321b6a16844fc24381f384da80
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-c/author
sha: bd21202f1
tree: 3ae5d0e2a8d959c2621b13a0e28d46780a93aae7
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

The library's routes resolve the request's workspace with the projects' switch off (switched on alone, ahead of the flip). In the scratch tree:

```diff
--- a/voc-datalake/lambda/api/projects_handler.py
+++ b/voc-datalake/lambda/api/projects_handler.py
@@ -544,3 +544,8 @@
     fresh = (method not in ('GET', 'HEAD') and key not in _POSTED_READS) or key in _FRESH_READS
-    scope = project_request_scope.project_scope(raw_event, fresh=fresh)
-    if scope.workspace is not None and key not in THREADED_ROUTES:
+    saved = project_request_scope.RESOLVE
+    project_request_scope.RESOLVE = saved or key in COMPANY_PERSONA_ROUTES
+    try:
+        scope = project_request_scope.project_scope(raw_event, fresh=fresh)
+    finally:
+        project_request_scope.RESOLVE = saved
+    if scope.workspace is not None and key not in THREADED_ROUTES:
```

## Red

```
_ test_with_the_seam_off_the_generate_is_the_deployments_librarys_job_whatever_the_header _
<scratch>/voc-datalake/lambda/api/test/test_company_personas_jobs_workspace.py:62: in test_with_the_seam_off_the_generate_is_the_deployments_librarys_job_whatever_the_header
    assert status in (200, 202), body
E   AssertionError: {'success': False, 'error': 'Workspace not found'}
E   assert 404 in (200, 202)
FAILED <scratch>/voc-datalake/lambda/api/test/test_company_personas_jobs_workspace.py::test_with_the_seam_off_the_generate_is_the_deployments_librarys_job_whatever_the_header
============================== 1 failed in 1.54s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_company_personas_jobs_workspace.py::test_with_the_seam_off_the_generate_is_the_deployments_librarys_job_whatever_the_header
============================== 1 passed in 1.19s ===============================
```

```
============================== 1 passed in 1.37s ===============================
```

```
============================== 1 passed in 1.37s ===============================
```

## Reasons

- **tests_item**: with the seam off the deployment's admin's generate naming B is the deployment's library's job (its row under `PROJECT#company_personas`, none under B's) and its event names no workspace.
- **real_path**: the projects API's generate route runs through its Powertools app and middleware over moto's projects, jobs and feedback tables, with the real start (`_start_persona_generation`, `_started_job`, `_job_event`); the seam's `RESOLVE` is set by the test. Only the generator's asynchronous invoke is recorded (the edge).
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected names, statuses, keys and calls are the test's literals (each library's persona names its scope) or rows read back from the tables, not values the API computed.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/api/test/` under the testpaths, with no skip mark.
