---
item: 7.303.00
test: voc-datalake/lambda/api/test/test_persona_copy_routes_workspace.py::test_a_project_of_another_scope_is_no_copy_source[proj_20261127090000_dddd3333]
digest: 30cc4db22f815ecdebad8b0e4f513784bfc60952e9e8583816f3427f910998da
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

The persona copy and promote take their workspace (3h-S3c part 5, its last), behind the projects seam.
- The 3 routes (`PERSONA_COPY_ROUTES`: a project persona's promote, a project's copy sources and its copy) act in the
  request's scope, as the projects API's middleware resolves it.
- The promote copies a project persona into the workspace's own company persona library through the library's own
  gate (`require_library_admin`: only that workspace's admin, never the deployment's `admins` group), reading the
  request's scope once for its gate and its keys.
- The copy sources are the workspace's library and the caller's projects there, and a copy never leaves the scope.
- `NOT_YET` no longer names 3h-S3c.
- With the projects' switch off (`RESOLVE` off, as in production until the flip) all three are the deployment's
  whatever the request's `X-Workspace-Id`, exactly as before.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_persona_copy_routes_workspace.py::test_a_project_of_another_scope_is_no_copy_source[proj_20261127090000_dddd3333]'
```

Every run below is this command, run from the root of a scratch tree checked out at bd21202f1 (the carry's base) whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carried staged tree (`diff -rq` empty). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

A source project missing in the request's scope is looked up in the deployment's, and its membership check is skipped. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/persona_copy_routes.py
+++ b/voc-datalake/lambda/shared/persona_copy_routes.py
@@ -202,4 +202,5 @@
         raise NotFoundError(PROJECT_NOT_FOUND)
-    meta = _live_meta(source_id, workspace=_workspace())
-    if not _is_owner_or_member(meta, _caller()):
-        raise NotFoundError(PROJECT_NOT_FOUND)
+    try:
+        meta = _live_meta(source_id, workspace=_workspace())
+    except NotFoundError:
+        meta = _live_meta(source_id, workspace=None)
```

## Red

```
_ test_a_project_of_another_scope_is_no_copy_source[proj_20261127090000_dddd3333] _
<scratch>/voc-datalake/lambda/api/test/test_persona_copy_routes_workspace.py:196: in test_a_project_of_another_scope_is_no_copy_source
    assert (status, answer.get('error')) == (404, 'Project not found')
E   AssertionError: assert (404, 'Persona not found') == (404, 'Project not found')
E     
E     At index 1 diff: 'Persona not found' != 'Project not found'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_persona_copy_routes_workspace.py::test_a_project_of_another_scope_is_no_copy_source[proj_20261127090000_dddd3333]
============================== 1 failed in 1.09s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_persona_copy_routes_workspace.py::test_a_project_of_another_scope_is_no_copy_source[proj_20261127090000_dddd3333]
============================== 1 passed in 0.87s ===============================
```

```
============================== 1 passed in 1.48s ===============================
```

```
============================== 1 passed in 0.98s ===============================
```

## Reasons

- **tests_item**: the deployment's project as a copy source in A is the 404 of a missing project there, and nothing is copied.
- **real_path**: the projects API's own routes run through its Powertools app and middleware (`world(...)`, test_project_routes_workspace.py's two workspaces and the deployment in moto), with the real scope, project gate, library gate (`require_library_admin`) and copy (`shared/persona_copy.py`). The seam's `RESOLVE` is set on by the test, as the flip will set it.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected statuses, names, ids and rows are the test's literals (each scope's persona names
  it) or rows read back from the tables, not values the API computed.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/api/test/` under the testpaths, with no skip mark.
