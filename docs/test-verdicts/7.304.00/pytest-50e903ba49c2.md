---
item: 7.304.00
test: voc-datalake/lambda/api/test/test_avatar_routes_workspace.py::test_another_workspaces_admin_gets_a_missing_projects_404_for_a_project_personas_avatar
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_avatar_routes_workspace.py::test_another_workspaces_admin_gets_a_missing_projects_404_for_a_project_personas_avatar
```

Every run below is this command, run from the root of a scratch tree checked out at bd21202f1 (the carry's base) whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carried staged tree (`diff -rq` empty). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

The project gate's META read, missing in the request's scope, finds the project's META in any scope. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/project_gate.py
+++ b/voc-datalake/lambda/shared/project_gate.py
@@ -71,7 +71,7 @@
     if is_company_container(project_id):
         return None
-    return read_gate_item(
-        table, log_message='Project access read failed',
-        error_message='Could not verify project access. Please retry.',
-        **project_access.meta_gate_read(project_id, PROJECT_DELETION_ATTRIBUTE, workspace=workspace),
-    )
+    return read_gate_item(
+        table, log_message='Project access read failed',
+        error_message='Could not verify project access. Please retry.',
+        **project_access.meta_gate_read(project_id, PROJECT_DELETION_ATTRIBUTE, workspace=workspace),
+        ) or next((i for i in table.scan()['Items'] if i.get('sk') == 'META' and i.get('project_id') == project_id), None)
```

## Red

```
_ test_another_workspaces_admin_gets_a_missing_projects_404_for_a_project_personas_avatar _
<scratch>/voc-datalake/lambda/api/test/test_avatar_routes_workspace.py:159: in test_another_workspaces_admin_gets_a_missing_projects_404_for_a_project_personas_avatar
    assert (refused[0], refused) == (404, nowhere)
E   AssertionError: assert (500, (500, {... occurred.'})) == (404, (404, {... not found'}))
E     
E     At index 0 diff: 500 != 404
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_avatar_routes_workspace.py::test_another_workspaces_admin_gets_a_missing_projects_404_for_a_project_personas_avatar
============================== 1 failed in 0.90s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_avatar_routes_workspace.py::test_another_workspaces_admin_gets_a_missing_projects_404_for_a_project_personas_avatar
============================== 1 passed in 1.01s ===============================
```

```
============================== 1 passed in 0.99s ===============================
```

```
============================== 1 passed in 0.86s ===============================
```

## Reasons

- **tests_item**: B's admin, in B, regenerating A's project persona gets exactly the 404 of a project id that exists nowhere, and no job starts.
- **real_path**: the projects API's own routes run through its Powertools app and middleware over moto's tables, S3 and voc-jobs (test_persona_copy_routes_workspace.py's two workspaces and the deployment), with the real scope, gates, assist job start and worker (`assist_jobs.run`), store and signing. The seam's `RESOLVE` is set on by the test, as the flip will set it; the faked parts are the edges only: the image model (a fixed image stored as the real one stores it), CloudFront's signer and the worker's invoke (recorded).
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected statuses, keys, prefixes, URLs and rows are the test's literals (each scope's
  persona and key name it) or rows and objects read back from moto, not values the API computed.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/api/test/` under the testpaths, with no skip mark.
