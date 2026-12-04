---
item: 7.304.00
test: voc-datalake/lambda/api/test/test_avatar_routes_workspace.py::test_a_caller_outside_the_workspace_gets_the_404_of_no_workspace_and_no_job_starts[project-b-admin-naming-a]
digest: fae7bff3384875e65ce12b4dc1704b5bb252f7cf2b9a1ffd0b1dbbde2126c863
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

A workspace's persona avatars are made, served and regenerated in that workspace (3h-S6), behind the projects seam.
- Both regenerate routes (`AVATAR_ROUTES`: a project persona's and a library persona's) check the persona in the
  request's scope and start its assist job there; the worker regenerates in the job's workspace: the persona read,
  the new image under that workspace's own `ws/{ws}/avatars/`, the row's update, the superseded images' sweep and
  the signed URL.
- A workspace's avatar is signed only for a reader of that workspace, as `https://{cdn}/ws/{ws}/avatars/...`, the path
  the distribution's `/ws/{one id}/avatars/*` behaviour serves signed; any other scope's key gives no URL.
- A workspace's persona generation and import make their avatars there too (the skip before 3h-S6 is lifted), and
  the chat context signs a workspace's own avatars for the assistant, which never signs one itself.
- With the projects' switch off (`RESOLVE` off, as in production until the flip) both routes are the deployment's
  whatever the header, and no job names a workspace, exactly as before.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_avatar_routes_workspace.py::test_a_caller_outside_the_workspace_gets_the_404_of_no_workspace_and_no_job_starts[project-b-admin-naming-a]'
```

Every run below is this command, run from the root of a scratch tree checked out at bd21202f1 (the carry's base) whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carried staged tree (`diff -rq` empty). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

A regenerate naming a workspace the caller may not enter falls back to the deployment's scope instead of the one 404. In the scratch tree:

```diff
--- a/voc-datalake/lambda/api/projects_handler.py
+++ b/voc-datalake/lambda/api/projects_handler.py
@@ -544,3 +544,8 @@
     fresh = (method not in ('GET', 'HEAD') and key not in _POSTED_READS) or key in _FRESH_READS
-    scope = project_request_scope.project_scope(raw_event, fresh=fresh)
-    if scope.workspace is not None and key not in THREADED_ROUTES:
+    try:
+        scope = project_request_scope.project_scope(raw_event, fresh=fresh)
+    except NotFoundError:
+        if key not in AVATAR_ROUTES:
+            raise
+        scope = DEPLOYMENT
+    if scope.workspace is not None and key not in THREADED_ROUTES:
```

## Red

```
_ test_a_caller_outside_the_workspace_gets_the_404_of_no_workspace_and_no_job_starts[project-b-admin-naming-a] _
<scratch>/voc-datalake/lambda/api/test/test_avatar_routes_workspace.py:153: in test_a_caller_outside_the_workspace_gets_the_404_of_no_workspace_and_no_job_starts
    assert answers == [NO_WORKSPACE, NO_WORKSPACE]
E   AssertionError: assert [(500, {'erro... occurred.'})] == [(404, {'succ... not found'})]
E     
E     At index 0 diff: (500, {'error': 'Internal server error', 'message': 'An unexpected error occurred.'}) != (404, {'success': False, 'error': 'Workspace not found'})
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_avatar_routes_workspace.py::test_a_caller_outside_the_workspace_gets_the_404_of_no_workspace_and_no_job_starts[project-b-admin-naming-a]
============================== 1 failed in 1.17s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_avatar_routes_workspace.py::test_a_caller_outside_the_workspace_gets_the_404_of_no_workspace_and_no_job_starts[project-b-admin-naming-a]
============================== 1 passed in 0.91s ===============================
```

```
============================== 1 passed in 0.86s ===============================
```

```
============================== 1 passed in 0.86s ===============================
```

## Reasons

- **tests_item**: B's admin regenerating A's project persona with A's `X-Workspace-Id` (and that answer for a workspace id that names none) is the one 404, and no job starts and no image is written.
- **real_path**: the projects API's own routes run through its Powertools app and middleware over moto's tables, S3 and voc-jobs (test_persona_copy_routes_workspace.py's two workspaces and the deployment), with the real scope, gates, assist job start and worker (`assist_jobs.run`), store and signing. The seam's `RESOLVE` is set on by the test, as the flip will set it; the faked parts are the edges only: the image model (a fixed image stored as the real one stores it), CloudFront's signer and the worker's invoke (recorded).
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected statuses, keys, prefixes, URLs and rows are the test's literals (each scope's
  persona and key name it) or rows and objects read back from moto, not values the API computed.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/api/test/` under the testpaths, with no skip mark.
