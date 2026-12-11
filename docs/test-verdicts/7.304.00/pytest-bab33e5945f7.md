---
item: 7.304.00
test: voc-datalake/lambda/api/test/test_avatar_routes_workspace.py::test_a_caller_outside_the_workspace_gets_the_404_of_no_workspace_and_no_job_starts[project-b-admin-naming-a]
digest: 731b33e0e69a8bae12111e8c25de8eb3978a1411a2eedede604ba6ab4026a4fb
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

A regenerate naming a workspace the caller may not enter falls back to the deployment's scope instead of the one 404.

```diff
diff --git a/voc-datalake/lambda/api/projects_handler.py b/voc-datalake/lambda/api/projects_handler.py
--- a/voc-datalake/lambda/api/projects_handler.py
+++ b/voc-datalake/lambda/api/projects_handler.py
@@ -556,7 +556,12 @@
     key = (method, template)
     # A write resolves the membership from the table, never the warm cache; so does the picker (it answers addresses).
     fresh = (method not in ('GET', 'HEAD') and key not in _POSTED_READS) or key in _FRESH_READS
-    scope = project_request_scope.project_scope(raw_event, fresh=fresh)
+    try:
+        scope = project_request_scope.project_scope(raw_event, fresh=fresh)
+    except NotFoundError:
+        if key not in AVATAR_ROUTES:
+            raise
+        scope = DEPLOYMENT
     if scope.workspace is None and project_request_scope.RESOLVE:
         raise ConflictError(project_request_scope.WORKSPACE_REQUIRED,
                             code=project_request_scope.WORKSPACE_REQUIRED_CODE)
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_avatar_routes_workspace.py F           [100%]
voc-datalake/lambda/api/test/test_avatar_routes_workspace.py:153: in test_a_caller_outside_the_workspace_gets_the_404_of_no_workspace_and_no_job_starts
E   AssertionError: assert [(409, {'succ...e_required'})] == [(404, {'succ... not found'})]
E     
E     At index 0 diff: (409, {'success': False, 'error': 'Projects are kept in workspaces on this deployment: open a workspace first.', 'code': 'workspace_required'}) != (404, {'success': False, 'error': 'Workspace not found'})
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_avatar_routes_workspace.py::test_a_caller_outside_the_workspace_gets_the_404_of_no_workspace_and_no_job_starts[project-b-admin-naming-a]
========================= 1 failed, 1 warning in 1.04s =========================
```

## Green

After `projects_handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_avatar_routes_workspace.py .           [100%]
========================= 1 passed, 1 warning in 0.98s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_avatar_routes_workspace.py .           [100%]
========================= 1 passed, 1 warning in 0.98s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_avatar_routes_workspace.py .           [100%]
========================= 1 passed, 1 warning in 0.98s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **tests_item**: B's admin regenerating A's project persona with A's `X-Workspace-Id` (and that answer for a workspace id that names none) is the one 404, and no job starts and no image is written.
- **real_path**: the projects API's own routes run through its Powertools app and middleware over moto's tables, S3 and voc-jobs (test_persona_copy_routes_workspace.py's two workspaces and the deployment), with the real scope, gates, assist job start and worker (`assist_jobs.run`), store and signing. The seam's `RESOLVE` is set on by the test, as the flip will set it; the faked parts are the edges only: the image model (a fixed image stored as the real one stores it), CloudFront's signer and the worker's invoke (recorded).
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected statuses, keys, prefixes, URLs and rows are the test's literals (each scope's
  persona and key name it) or rows and objects read back from moto, not values the API computed.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/api/test/` under the testpaths, with no skip mark.
- **Re-recorded** by voc-eval/228 on voc-lead's carry of the five (7.306.00 to 7.310.00) and its landing fixes (tree 447d95b6, at 1af767042): its file or one it imports changed (S12a-2a's 409 for a request naming no workspace, and the landing's suite fixes), which moved its digest. Its earlier break's lines moved (S12a-2a's check now sits between them), so it is on the same rule at the code's new place. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.304.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
