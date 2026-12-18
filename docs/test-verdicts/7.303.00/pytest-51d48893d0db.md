---
item: 7.303.00
test: voc-datalake/lambda/api/test/test_persona_copy_routes_workspace.py::test_no_one_but_the_workspaces_admin_promotes[viewer-in-the-deployments-admins]
digest: 38b61a7deecf83d6e02b005cdadec925889d8c818bd6e57e3650fafc177403e4
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-c/author
sha: 2038bc33e
tree: 94c6cc19314370b60df82b6a76c1bcea497c79db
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_persona_copy_routes_workspace.py::test_no_one_but_the_workspaces_admin_promotes[viewer-in-the-deployments-admins]'
```

Every run below is this command, run from the root of a scratch tree checked out at bd21202f1 (the carry's base) whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carried staged tree (`diff -rq` empty). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

Two walls taken down together: the workspace's viewer role no longer caps a project role at viewer (Vi is an editor on A's project's own member map), and the promote's library gate is skipped.

```diff
diff --git a/voc-datalake/lambda/shared/project_access.py b/voc-datalake/lambda/shared/project_access.py
--- a/voc-datalake/lambda/shared/project_access.py
+++ b/voc-datalake/lambda/shared/project_access.py
@@ -572,7 +572,7 @@
         role = ROLE_EDITOR
     if role is None:
         role = _member_role(meta, caller)
-    return ROLE_VIEWER if role and workspace_role == ROLE_VIEWER else role
+    return role
 
 
 def public_owner(meta: Mapping[str, Any]) -> dict[str, str] | None:
diff --git a/voc-datalake/lambda/shared/persona_copy_routes.py b/voc-datalake/lambda/shared/persona_copy_routes.py
--- a/voc-datalake/lambda/shared/persona_copy_routes.py
+++ b/voc-datalake/lambda/shared/persona_copy_routes.py
@@ -112,7 +112,7 @@
     read unless the caller is the library's admin acting for themselves (``require_library_admin``: the deployment's
     ``admins`` on its library, only the workspace's admin role on a workspace's, 3h-S3c part 5). The gate and the keys
     read the one scope, the request's."""
-    company_personas_routes.require_library_admin()
+    pass  # (the library gate skipped)
     workspace = _workspace()
     meta = _live_meta(project_id, workspace=workspace)
     ensure_company_personas_meta(_table(), workspace=workspace)
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_persona_copy_routes_workspace.py F     [100%]
voc-datalake/lambda/api/test/test_persona_copy_routes_workspace.py:151: in test_no_one_but_the_workspaces_admin_promotes
E   assert 201 == 403
FAILED voc-datalake/lambda/api/test/test_persona_copy_routes_workspace.py::test_no_one_but_the_workspaces_admin_promotes[viewer-in-the-deployments-admins]
========================= 1 failed, 1 warning in 0.86s =========================
```

## Green

After `project_access.py`, `persona_copy_routes.py` were copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_persona_copy_routes_workspace.py .     [100%]
========================= 1 passed, 1 warning in 0.81s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_persona_copy_routes_workspace.py .     [100%]
========================= 1 passed, 1 warning in 0.87s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_persona_copy_routes_workspace.py .     [100%]
========================= 1 passed, 1 warning in 0.84s =========================
```

## Reasons

- **tests_item**: A's viewer who is in the deployment's `admins` group is refused (403) promoting in A, and nothing changes.
- **real_path**: the projects API's own routes run through its Powertools app and middleware (`world(...)`, test_project_routes_workspace.py's two workspaces and the deployment in moto), with the real scope, project gate, library gate (`require_library_admin`) and copy (`shared/persona_copy.py`). The seam's `RESOLVE` is set on by the test, as the flip will set it.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red). Note: three walls refuse this caller, each alone. (1) The deployment's `admins` group never reaches a workspace caller's `is_admin`, so swapping the promote's gate back to the deployment's (`require_admin_caller`), or counting `is_admin` in the admin bypass, leaves the test green. (2) The workspace's viewer role caps Vi's project role at viewer, so the projects API's edit gate refuses the promote. (3) The library gate refuses anyone but A's admin. The break above takes down (2) and (3); a probe showed the 403 came from (2) with only (3) down.
- **not_tautology**: the expected statuses, names, ids and rows are the test's literals (each scope's persona names
  it) or rows read back from the tables, not values the API computed.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/api/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree 6ec8e31e at f7af9095d (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/245 on voc-lead's train 16 (at 43aa2230c) as 7.303.00, for its own evaluator, whose session was not running: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 18 (at a2c912d05) as 7.303.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 20 (at 23b785e67) as 7.303.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.303.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.615.00 (at 2038bc33e, tree 94c6cc19): train 7.615.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
