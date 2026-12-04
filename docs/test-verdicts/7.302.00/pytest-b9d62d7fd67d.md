---
item: 7.302.00
test: voc-datalake/lambda/api/test/test_company_personas_workspace.py::test_the_librarys_avatars_are_signed_in_the_requests_scope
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_company_personas_workspace.py::test_the_librarys_avatars_are_signed_in_the_requests_scope
```

Every run below is this command, run from the root of a scratch tree checked out at bd21202f1 (the carry's base) whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carried staged tree (`diff -rq` empty). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

The library's avatars are signed in the deployment's scope whatever the request's. In the scratch tree:

```diff
--- a/voc-datalake/lambda/api/projects_handler.py
+++ b/voc-datalake/lambda/api/projects_handler.py
@@ -5982,2 +5982,2 @@
                                                                    workspace=_request_scope().workspace),
-    sign_avatars=lambda personas: projects.with_signed_avatars(personas, workspace=_request_scope().workspace),
+    sign_avatars=lambda personas: projects.with_signed_avatars(personas, workspace=None),
```

## Red

```
__________ test_the_librarys_avatars_are_signed_in_the_requests_scope __________
<scratch>/voc-datalake/lambda/api/test/test_company_personas_workspace.py:253: in test_the_librarys_avatars_are_signed_in_the_requests_scope
    assert signed == [WS_A, None]
E   AssertionError: assert [None, None] == ['ws_01JC3Q8Z...B6C7D8', None]
E     
E     At index 0 diff: None != 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_company_personas_workspace.py::test_the_librarys_avatars_are_signed_in_the_requests_scope
============================== 1 failed in 1.11s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_company_personas_workspace.py::test_the_librarys_avatars_are_signed_in_the_requests_scope
============================== 1 passed in 1.24s ===============================
```

```
============================== 1 passed in 1.34s ===============================
```

```
============================== 1 passed in 1.35s ===============================
```

## Reasons

- **tests_item**: the library's avatars are signed in the request's scope at call time: A's reader signs with A's workspace (no workspace avatar is signed until 3h-S6, so its `avatar_url` is None), the deployment's with none.
- **real_path**: the projects API's own routes run through its Powertools app and middleware (`world(...)`, test_project_routes_workspace.py's two workspaces and the deployment in moto), with the real scope, gates (`require_library_admin`, `admin_bypass`) and library store (`shared/company_personas.py`). The seam's `RESOLVE` is set on by the test, as the flip will set it. Only the job ops that start Lambda jobs are recorded instead of run (the `jobs` fixture), where a case uses them.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected names, statuses, keys and calls are the test's literals (each library's persona names its scope) or rows read back from the tables, not values the API computed.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/api/test/` under the testpaths, with no skip mark.
