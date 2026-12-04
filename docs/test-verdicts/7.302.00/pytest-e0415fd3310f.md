---
item: 7.302.00
test: voc-datalake/lambda/api/test/test_company_personas_workspace.py::test_every_threaded_library_route_has_its_isolation_case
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_company_personas_workspace.py::test_every_threaded_library_route_has_its_isolation_case
```

Every run below is this command, run from the root of a scratch tree checked out at bd21202f1 (the carry's base) whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carried staged tree (`diff -rq` empty). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

The note route is left out of `COMPANY_PERSONA_ROUTES`. In the scratch tree:

```diff
--- a/voc-datalake/lambda/api/projects_handler.py
+++ b/voc-datalake/lambda/api/projects_handler.py
@@ -426,3 +426,2 @@
     ('PUT', '/company-personas/<persona_id>'), ('DELETE', '/company-personas/<persona_id>'),
-    ('POST', '/company-personas/<persona_id>/notes'),
-})
+})
```

## Red

```
___________ test_every_threaded_library_route_has_its_isolation_case ___________
<scratch>/voc-datalake/lambda/api/test/test_company_personas_workspace.py:115: in test_every_threaded_library_route_has_its_isolation_case
    assert set(TEMPLATES.values()) == projects_handler.COMPANY_PERSONA_ROUTES
E   AssertionError: assert {('DELETE', '...nerate'), ...} == frozenset({('...mport'), ...})
E     
E     Extra items in the left set:
E     ('POST', '/company-personas/<persona_id>/notes')
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_company_personas_workspace.py::test_every_threaded_library_route_has_its_isolation_case
============================== 1 failed in 0.63s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_company_personas_workspace.py::test_every_threaded_library_route_has_its_isolation_case
============================== 1 passed in 0.75s ===============================
```

```
============================== 1 passed in 0.57s ===============================
```

```
============================== 1 passed in 0.55s ===============================
```

## Reasons

- **tests_item**: every route of `COMPANY_PERSONA_ROUTES` has its isolation case in this file (and only those), and none of them is still in `NOT_YET`.
- **real_path**: the projects API's own routes run through its Powertools app and middleware (`world(...)`, test_project_routes_workspace.py's two workspaces and the deployment in moto), with the real scope, gates (`require_library_admin`, `admin_bypass`) and library store (`shared/company_personas.py`). The seam's `RESOLVE` is set on by the test, as the flip will set it. Only the job ops that start Lambda jobs are recorded instead of run (the `jobs` fixture), where a case uses them.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected names, statuses, keys and calls are the test's literals (each library's persona names its scope) or rows read back from the tables, not values the API computed.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/api/test/` under the testpaths, with no skip mark.
