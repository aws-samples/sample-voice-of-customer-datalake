---
item: 7.302.00
test: voc-datalake/lambda/api/test/test_company_personas_workspace.py::test_no_one_but_the_workspaces_admin_writes_its_library[viewer-in-the-deployments-admins-update]
digest: 79930f77c34af035af84a18b85983da9e3fe183dbe61c1eb2fd9d9353c07e493
verdict: ACCEPT
evaluator: voc-eval/231
author: voc-mp-c/author
sha: 3a35cad73
tree: 6d50bd377617f86a683cd066d7f8637b37b34377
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_company_personas_workspace.py::test_no_one_but_the_workspaces_admin_writes_its_library[viewer-in-the-deployments-admins-update]'
```

Every run below is this command, run from the root of a scratch tree checked out at bd21202f1 (the carry's base) whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carried staged tree (`diff -rq` empty). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

The deployment's `admins` group passes the workspace library's admin gate. In the scratch tree.

```diff
diff --git a/voc-datalake/lambda/shared/company_personas_routes.py b/voc-datalake/lambda/shared/company_personas_routes.py
--- a/voc-datalake/lambda/shared/company_personas_routes.py
+++ b/voc-datalake/lambda/shared/company_personas_routes.py
@@ -112,7 +112,7 @@
 def _require_workspace_library_admin() -> None:
     """403 unless the caller is the request's workspace's admin, acting for themselves (``admin_bypass``, which audits
     a platform admin's elevation; a delegated credential is never one)."""
-    if request_caller().delegated or not project_access.admin_bypass(request_caller(), request_scope().membership):
+    if request_caller().delegated or not (acts_as_admin(request_caller()) or project_access.admin_bypass(request_caller(), request_scope().membership)):
         raise AuthorizationError('Admin access required')
 
 
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_company_personas_workspace.py F        [100%]
voc-datalake/lambda/api/test/test_company_personas_workspace.py:189: in test_no_one_but_the_workspaces_admin_writes_its_library
E   assert 200 == 403
FAILED voc-datalake/lambda/api/test/test_company_personas_workspace.py::test_no_one_but_the_workspaces_admin_writes_its_library[viewer-in-the-deployments-admins-update]
========================= 1 failed, 1 warning in 0.79s =========================
```

## Green

After `company_personas_routes.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_company_personas_workspace.py .        [100%]
========================= 1 passed, 1 warning in 0.76s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_company_personas_workspace.py .        [100%]
========================= 1 passed, 1 warning in 0.81s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_company_personas_workspace.py .        [100%]
========================= 1 passed, 1 warning in 0.77s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **tests_item**: A's viewer who is in the deployment's `admins` group is refused (403) editing a persona of A's library, with nothing written and no job started.
- **real_path**: the projects API's own routes run through its Powertools app and middleware (`world(...)`, test_project_routes_workspace.py's two workspaces and the deployment in moto), with the real scope, gates (`require_library_admin`, `admin_bypass`) and library store (`shared/company_personas.py`). The seam's `RESOLVE` is set on by the test, as the flip will set it. Only the job ops that start Lambda jobs are recorded instead of run (the `jobs` fixture), where a case uses them.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected names, statuses, keys and calls are the test's literals (each library's persona names its scope) or rows read back from the tables, not values the API computed.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/api/test/` under the testpaths, with no skip mark.
- **Re-recorded** by voc-eval/228 on voc-lead's carry of the five (7.306.00 to 7.310.00) and its landing fixes (tree 447d95b6, at 1af767042): its file or one it imports changed (S12a-2a's 409 for a request naming no workspace, and the landing's suite fixes), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/231 on voc-lead's train (7.320.00 to 7.337.01 and its landing fixes, at 3a35cad73): a file it reads changed on the train, which moved its digest. The Break, Red and Green above are this run's, the break the earlier verdict's own, applied to the file as it is now.
