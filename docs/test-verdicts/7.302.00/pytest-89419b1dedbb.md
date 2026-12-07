---
item: 7.302.00
test: voc-datalake/lambda/api/test/test_company_personas_workspace.py::test_a_caller_outside_the_workspace_gets_the_404_of_no_workspace_before_any_read[another-workspaces-header-update]
digest: 96ba7edf5c7fe9fbfcbdd48308828bf30cd6906a7baf99c3394da11412303a74
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-c/author
sha: 43aa2230cf21bc254688b50abdda96355a069c94
tree: 04d61e96e75ad613745f44188aa8cc567cdd763e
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_company_personas_workspace.py::test_a_caller_outside_the_workspace_gets_the_404_of_no_workspace_before_any_read[another-workspaces-header-update]'
```

Every run below is this command, run from the root of a scratch tree checked out at bd21202f1 (the carry's base) whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carried staged tree (`diff -rq` empty). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

A library request naming a workspace the caller may not enter falls back to the deployment's library instead of the one 404.

```diff
diff --git a/voc-datalake/lambda/api/projects_handler.py b/voc-datalake/lambda/api/projects_handler.py
--- a/voc-datalake/lambda/api/projects_handler.py
+++ b/voc-datalake/lambda/api/projects_handler.py
@@ -546,7 +546,12 @@
     key = (method, template)
     # A write resolves the membership from the table, never the warm cache; so does the picker (it answers addresses).
     fresh = (method not in ('GET', 'HEAD') and key not in _POSTED_READS) or key in _FRESH_READS
-    scope = project_request_scope.project_scope(raw_event, fresh=fresh)
+    try:
+        scope = project_request_scope.project_scope(raw_event, fresh=fresh)
+    except NotFoundError:
+        if key not in COMPANY_PERSONA_ROUTES:
+            raise
+        scope = DEPLOYMENT
     if scope.workspace is None and project_request_scope.RESOLVE:
         raise ConflictError(project_request_scope.WORKSPACE_REQUIRED,
                             code=project_request_scope.WORKSPACE_REQUIRED_CODE)
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_ test_a_caller_outside_the_workspace_gets_the_404_of_no_workspace_before_any_read[another-workspaces-header-update] _
voc-datalake/lambda/api/test/test_company_personas_workspace.py:158: in test_a_caller_outside_the_workspace_gets_the_404_of_no_workspace_before_any_read
    assert answers == [NO_WORKSPACE, NO_WORKSPACE]
E   AssertionError: assert [(409, {'succ...e_required'})] == [(404, {'succ... not found'})]
E     
E     At index 0 diff: (409, {'success': False, 'error': 'Projects are kept in workspaces on this deployment: open a workspace first.', 'code': 'workspace_required'}) != (404, {'success': False, 'error': 'Workspace not found'})
E     Use -v to get more diff
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"answer:442","message":"Conflict error: Projects are kept in workspaces on this deployment: open a workspace first.","timestamp":"2026-12-06 12:00:00,736+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='274662727398608'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='274662727398944'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='274662727399280'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='274662727399616'>","workspace_id":"UNATTRIBUTED"}
{"level":"INFO","location":"lambda_handler:6109","message":"Returning response","timestamp":"2026-12-06 12:00:00,737+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='274662727398608'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='274662727398944'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='274662727399280'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='274662727399616'>","status_code":409,"workspace_id":"UNATTRIBUTED"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-06 12:00:00,737+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='274662727398608'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='274662727399280'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='274662727399616'>","cpu_ms":4.8,"wall_ms":4.8,"cpu_pct_of_allocation":690.8,"workspace_id":"UNATTRIBUTED"}
{"_aws":{"Timestamp":1796558400737,"CloudWatchMetrics":[{"Namespace":"VoC","Dimensions":[["function_name","service"]],"Metrics":[{"Name":"ColdStart","Unit":"Count"}]}]},"function_name":"<MagicMock name='mock.lambda_context.function_name' id='274662727398608'>","service":"test-voc-api","ColdStart":[1.0]}
{"level":"INFO","location":"answer:442","message":"Conflict error: Projects are kept in workspaces on this deployment: open a workspace first.","timestamp":"2026-12-06 12:00:00,739+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='274662727398608'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='274662727398944'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='274662727399280'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='274662727399616'>","workspace_id":"UNATTRIBUTED"}
{"level":"INFO","location":"lambda_handler:6109","message":"Returning response","timestamp":"2026-12-06 12:00:00,739+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='274662727398608'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='274662727398944'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='274662727399280'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='274662727399616'>","status_code":409,"workspace_id":"UNATTRIBUTED"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-06 12:00:00,739+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='274662727398608'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='274662727399280'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='274662727399616'>","cpu_ms":1.8,"wall_ms":1.8,"cpu_pct_of_allocation":690.7,"workspace_id":"UNATTRIBUTED"}
------------------------------ Captured log call -------------------------------
INFO     test-voc-api:api.py:442 Conflict error: Projects are kept in workspaces on this deployment: open a workspace first.
INFO     test-voc-api:projects_handler.py:6109 Returning response
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
INFO     test-voc-api:api.py:442 Conflict error: Projects are kept in workspaces on this deployment: open a workspace first.
INFO     test-voc-api:projects_handler.py:6109 Returning response
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_company_personas_workspace.py::test_a_caller_outside_the_workspace_gets_the_404_of_no_workspace_before_any_read[another-workspaces-header-update]
============================== 1 failed in 0.84s ===============================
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

============================== 1 passed in 0.78s ===============================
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

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_company_personas_workspace.py .        [100%]

============================== 1 passed in 0.77s ===============================
```

## Reasons

- **tests_item**: A's editor editing a library persona with B's `X-Workspace-Id` gets exactly the answer of a workspace id that names no workspace, the one 404 ('Workspace not found'), with nothing read and nothing written.
- **real_path**: the projects API's own routes run through its Powertools app and middleware (`world(...)`, test_project_routes_workspace.py's two workspaces and the deployment in moto), with the real scope, gates (`require_library_admin`, `admin_bypass`) and library store (`shared/company_personas.py`). The seam's `RESOLVE` is set on by the test, as the flip will set it. Only the job ops that start Lambda jobs are recorded instead of run (the `jobs` fixture), where a case uses them.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected names, statuses, keys and calls are the test's literals (each library's persona names its scope) or rows read back from the tables, not values the API computed.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/api/test/` under the testpaths, with no skip mark.
- **Re-recorded** by voc-eval/228 on voc-lead's carry of the five (7.306.00 to 7.310.00) and its landing fixes (tree 447d95b6, at 1af767042): its file or one it imports changed (S12a-2a's 409 for a request naming no workspace, and the landing's suite fixes), which moved its digest. Its earlier break's lines moved (S12a-2a's check now sits between them), so it is on the same rule at the code's new place. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/231 on voc-lead's train (7.320.00 to 7.337.01 and its landing fixes, at 3a35cad73): a file it reads changed on the train, which moved its digest. The Break, Red and Green above are this run's, the break the earlier verdict's own, applied to the file as it is now.
- **Re-recorded** by voc-eval3/1: Re-recorded at train 7's frozen f7af9095d (voc-mp-g's S7 series, 7.351.00 to 7.359.00, and its landing fixes moved this test's digest): the verdict's own break replayed on today's code, red at its assertion, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 16's frozen sha (43aa2230c): the entry moved with the S7 stack's and the landing fixes' edits to its test file or the files it reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
