---
item: 7.303.00
test: voc-datalake/lambda/shared/test/test_persona_copy_workspace.py::test_the_promote_in_a_workspace_refuses_anyone_but_its_admin_before_any_read[scope0]
digest: 3405bc40e7de28d928d367a6583d2bf29f4acfdd93c33449a2bfc3cc70aa61a8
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_persona_copy_workspace.py::test_the_promote_in_a_workspace_refuses_anyone_but_its_admin_before_any_read[scope0]'
```

Every run below is this command, run from the root of a scratch tree checked out at bd21202f1 (the carry's base) whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carried staged tree (`diff -rq` empty). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

The promote reads the project before its gate. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/persona_copy_routes.py
+++ b/voc-datalake/lambda/shared/persona_copy_routes.py
@@ -114,4 +114,4 @@
     read the one scope, the request's."""
-    company_personas_routes.require_library_admin()
-    workspace = _workspace()
-    meta = _live_meta(project_id, workspace=workspace)
+    workspace = _workspace()
+    meta = _live_meta(project_id, workspace=workspace)
+    company_personas_routes.require_library_admin()
```

## Red

```
_ test_the_promote_in_a_workspace_refuses_anyone_but_its_admin_before_any_read[scope0] _
<scratch>/voc-datalake/lambda/shared/test/test_persona_copy_workspace.py:140: in test_the_promote_in_a_workspace_refuses_anyone_but_its_admin_before_any_read
    _assert_the_promote_is_refused_before_any_read(world, Caller(subject='admin-sub', is_admin=True), _in(scope),
<scratch>/voc-datalake/lambda/shared/test/test_persona_copy_workspace.py:127: in _assert_the_promote_is_refused_before_any_read
    persona_copy_routes.promote('p1', 'persona_src')
<scratch>/voc-datalake/lambda/shared/persona_copy_routes.py:116: in promote
    meta = _live_meta(project_id, workspace=workspace)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
<scratch>/voc-datalake/lambda/shared/persona_copy_routes.py:89: in _live_meta
    raise NotFoundError(PROJECT_NOT_FOUND)
E   shared.exceptions.NotFoundError: Project not found
FAILED <scratch>/voc-datalake/lambda/shared/test/test_persona_copy_workspace.py::test_the_promote_in_a_workspace_refuses_anyone_but_its_admin_before_any_read[scope0]
============================== 1 failed in 0.88s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_persona_copy_workspace.py::test_the_promote_in_a_workspace_refuses_anyone_but_its_admin_before_any_read[scope0]
============================== 1 passed in 0.68s ===============================
```

```
============================== 1 passed in 0.66s ===============================
```

```
============================== 1 passed in 0.80s ===============================
```

## Reasons

- **tests_item**: in a workspace, a caller whom `admin_bypass` refuses there (a deployment admin included) gets the 403 before any table is opened, and nothing changes.
- **real_path**: `persona_copy_routes.promote` itself over moto's table and S3, with the real copy; only the request's scope, its caller and `admin_bypass`'s answer are set by the test (the edges the middleware and the membership provide).
- **fails_on_break**: with the break above, the test is red at its own `pytest.raises` (Red: the project read runs first and raises its `NotFoundError` where the gate's `AuthorizationError` was expected).
- **not_tautology**: the expected statuses, names, ids and rows are the test's literals (each scope's persona names
  it) or rows read back from the tables, not values the API computed.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
