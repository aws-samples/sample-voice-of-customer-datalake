---
item: 7.302.00
test: voc-datalake/lambda/api/test/test_company_personas_workspace.py::test_a_delegated_credential_is_never_the_librarys_admin
digest: bb068fa3e7a9481146f22bb8b8817e1a3208a68fef0bf2efdd4e1dff8c45956b
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-c/author
sha: f7af9095dcfea897c690ac27b7a7d72b712d6a08
tree: 6ec8e31ed274884e8345cae6bdb1d0e40d8efa92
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_company_personas_workspace.py::test_a_delegated_credential_is_never_the_librarys_admin
```

Every run below is this command, run from the root of a scratch tree checked out at bd21202f1 (the carry's base) whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carried staged tree (`diff -rq` empty). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

The workspace library's admin gate admits any member the workspace admits (`workspace_admits`), its admin role and the delegated check dropped. In the scratch tree.

```diff
diff --git a/voc-datalake/lambda/shared/company_personas_routes.py b/voc-datalake/lambda/shared/company_personas_routes.py
--- a/voc-datalake/lambda/shared/company_personas_routes.py
+++ b/voc-datalake/lambda/shared/company_personas_routes.py
@@ -112,7 +112,7 @@
 def _require_workspace_library_admin() -> None:
     """403 unless the caller is the request's workspace's admin, acting for themselves (``admin_bypass``, which audits
     a platform admin's elevation; a delegated credential is never one)."""
-    if request_caller().delegated or not project_access.admin_bypass(request_caller(), request_scope().membership):
+    if not project_access.workspace_admits(request_caller(), request_scope().membership):
         raise AuthorizationError('Admin access required')
 
 
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
___________ test_a_delegated_credential_is_never_the_librarys_admin ____________
voc-datalake/lambda/api/test/test_company_personas_workspace.py:284: in test_a_delegated_credential_is_never_the_librarys_admin
    assert status == 403
E   assert 200 == 403
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"lambda_handler:6097","message":"Returning response","timestamp":"2026-12-06 12:00:00,697+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='273124952025008'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='273124952022320'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='273124952021312'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='273124952026352'>","status_code":200,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-06 12:00:00,698+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='273124952025008'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='273124952021312'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='273124952026352'>","cpu_ms":12.0,"wall_ms":12.0,"cpu_pct_of_allocation":691.0,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"_aws":{"Timestamp":1796558400698,"CloudWatchMetrics":[{"Namespace":"VoC","Dimensions":[["function_name","service"]],"Metrics":[{"Name":"ColdStart","Unit":"Count"}]}]},"function_name":"<MagicMock name='mock.lambda_context.function_name' id='273124952025008'>","service":"test-voc-api","ColdStart":[1.0]}
------------------------------ Captured log call -------------------------------
INFO     test-voc-api:projects_handler.py:6097 Returning response
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_company_personas_workspace.py::test_a_delegated_credential_is_never_the_librarys_admin
============================== 1 failed in 0.80s ===============================
```

## Green

Three runs after restoring (`cmp` equal), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_company_personas_workspace.py .        [100%]

============================== 1 passed in 0.74s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_company_personas_workspace.py .        [100%]

============================== 1 passed in 0.74s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_company_personas_workspace.py .        [100%]

============================== 1 passed in 0.76s ===============================
```

## Reasons

- **tests_item**: an MCP credential minted by A's admin is refused (403) editing a persona of A's library, and nothing changes.
- **real_path**: the projects API's own routes run through its Powertools app and middleware (`world(...)`, test_project_routes_workspace.py's two workspaces and the deployment in moto), with the real scope, gates (`require_library_admin`, `admin_bypass`) and library store (`shared/company_personas.py`). The seam's `RESOLVE` is set on by the test, as the flip will set it. Only the job ops that start Lambda jobs are recorded instead of run (the `jobs` fixture), where a case uses them.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red). Note: dropping only the
  gate's `request_caller().delegated or` leaves this test green, and so does a gate on the stored `member_role`. The
  resolver caps a delegated caller's membership at editor, so `admin_bypass` refuses it already, and the explicit
  check is a second guard this route cannot show alone. The break above drops both (a gate on membership, not on the
  admin role).
- **not_tautology**: the expected names, statuses, keys and calls are the test's literals (each library's persona names its scope) or rows read back from the tables, not values the API computed.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/api/test/` under the testpaths, with no skip mark.
- **Re-recorded** by voc-eval/228 on voc-lead's carry of the five (7.306.00 to 7.310.00) and its landing fixes (tree 447d95b6, at 1af767042): its file or one it imports changed (S12a-2a's 409 for a request naming no workspace, and the landing's suite fixes), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/231 on voc-lead's train (7.320.00 to 7.337.01 and its landing fixes, at 3a35cad73): a file it reads changed on the train, which moved its digest. The Break, Red and Green above are this run's, the break the earlier verdict's own, applied to the file as it is now.
- **Re-recorded** by voc-eval3/1: Re-recorded at train 7's frozen f7af9095d (voc-mp-g's S7 series, 7.351.00 to 7.359.00, and its landing fixes moved this test's digest): the verdict's own break replayed on today's code, red at its assertion, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Red and Green above are this run's.
