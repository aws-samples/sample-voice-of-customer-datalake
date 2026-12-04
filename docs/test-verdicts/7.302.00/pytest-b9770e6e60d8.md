---
item: 7.302.00
test: voc-datalake/lambda/api/test/test_company_personas_workspace.py::test_the_admins_view_is_shown_without_the_elevations_audit
digest: f62eeb128bf5b57dc3ec1b43e9d3cd0ce88ef277f8184a8f86f02dde6ecfd716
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_company_personas_workspace.py::test_the_admins_view_is_shown_without_the_elevations_audit
```

Every run below is this command, run from the root of a scratch tree checked out at bd21202f1 (the carry's base) whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carried staged tree (`diff -rq` empty). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

The read's admin view goes through `admin_bypass`, which audits a platform admin's elevation, instead of `shows_admin_bypass`. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/company_personas_routes.py
+++ b/voc-datalake/lambda/shared/company_personas_routes.py
@@ -124,2 +124,2 @@
         return acts_as_admin(caller)
-    return not caller.delegated and project_access.shows_admin_bypass(caller, scope.membership)
+    return not caller.delegated and project_access.admin_bypass(caller, scope.membership)
```

## Red

```
__________ test_the_admins_view_is_shown_without_the_elevations_audit __________
<scratch>/voc-datalake/lambda/api/test/test_company_personas_workspace.py:271: in test_the_admins_view_is_shown_without_the_elevations_audit
    assert company_personas_routes._shows_admin(caller) is True
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
<scratch>/voc-datalake/lambda/shared/company_personas_routes.py:125: in _shows_admin
    return not caller.delegated and project_access.admin_bypass(caller, scope.membership)
                                    ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
<scratch>/voc-datalake/lambda/api/test/test_company_personas_workspace.py:266: in <lambda>
    monkeypatch.setattr(project_access, 'admin_bypass', lambda *_: (_ for _ in ()).throw(AssertionError('audited')))
                                                                   ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
<scratch>/voc-datalake/lambda/api/test/test_company_personas_workspace.py:266: in <genexpr>
    monkeypatch.setattr(project_access, 'admin_bypass', lambda *_: (_ for _ in ()).throw(AssertionError('audited')))
E   AssertionError: audited
FAILED <scratch>/voc-datalake/lambda/api/test/test_company_personas_workspace.py::test_the_admins_view_is_shown_without_the_elevations_audit
============================== 1 failed in 1.18s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_company_personas_workspace.py::test_the_admins_view_is_shown_without_the_elevations_audit
============================== 1 passed in 0.87s ===============================
```

```
============================== 1 passed in 0.69s ===============================
```

```
============================== 1 passed in 0.71s ===============================
```

## Reasons

- **tests_item**: `_shows_admin` in a workspace asks `shows_admin_bypass` (no audit) with the scope's membership, never `admin_bypass`, and a delegated caller never gets the admin's view.
- **real_path**: the projects API's own routes run through its Powertools app and middleware (`world(...)`, test_project_routes_workspace.py's two workspaces and the deployment in moto), with the real scope, gates (`require_library_admin`, `admin_bypass`) and library store (`shared/company_personas.py`). The seam's `RESOLVE` is set on by the test, as the flip will set it. Only the job ops that start Lambda jobs are recorded instead of run (the `jobs` fixture), where a case uses them.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected names, statuses, keys and calls are the test's literals (each library's persona names its scope) or rows read back from the tables, not values the API computed.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/api/test/` under the testpaths, with no skip mark.
