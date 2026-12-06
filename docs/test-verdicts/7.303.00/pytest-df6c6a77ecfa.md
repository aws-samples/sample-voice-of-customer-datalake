---
item: 7.303.00
test: voc-datalake/lambda/api/test/test_persona_copy_routes_workspace.py::test_another_librarys_persona_is_not_copied_into_the_workspace[cb]
digest: 0d99464b43e2834a48ab4062dc3c422da512af8ef4597d5c0362b9958b92919b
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_persona_copy_routes_workspace.py::test_another_librarys_persona_is_not_copied_into_the_workspace[cb]'
```

Every run below is this command, run from the root of a scratch tree checked out at bd21202f1 (the carry's base) whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carried staged tree (`diff -rq` empty). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

A source persona missing from the source container of the request's scope is looked up anywhere in the table. In the scratch tree.

```diff
diff --git a/voc-datalake/lambda/shared/persona_copy.py b/voc-datalake/lambda/shared/persona_copy.py
--- a/voc-datalake/lambda/shared/persona_copy.py
+++ b/voc-datalake/lambda/shared/persona_copy.py
@@ -53,6 +53,8 @@
     for persona_id in persona_ids:
         item = get_scoped_item(table, {'pk': project_pk(container, workspace=workspace), 'sk': f'PERSONA#{persona_id}'},
                                workspace, ConsistentRead=True)
+        if not item:
+            item = next((i for i in table.scan()['Items'] if i.get('sk') == f'PERSONA#{persona_id}'), None)
         if not item:
             raise NotFoundError(PERSONA_NOT_FOUND)
         personas.append(item)
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
______ test_another_librarys_persona_is_not_copied_into_the_workspace[cb] ______
voc-datalake/lambda/api/test/test_persona_copy_routes_workspace.py:186: in test_another_librarys_persona_is_not_copied_into_the_workspace
    assert (status, answer.get('error')) == (404, persona_copy.PERSONA_NOT_FOUND)
E   AssertionError: assert (201, None) == (404, 'Persona not found')
E     
E     At index 0 diff: 201 != 404
E     Use -v to get more diff
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"save_persona_items:116","message":"[PERSONA] Saving persona 1/1: bramble library persona","timestamp":"2026-12-06 12:00:00,657+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='278367278656080'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='278367278656416'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='278367278656752'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='278367278657088'>","workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"save_persona_items:118","message":"[PERSONA] Saved persona: bramble library persona","timestamp":"2026-12-06 12:00:00,662+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='278367278656080'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='278367278656416'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='278367278656752'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='278367278657088'>","workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"lambda_handler:6097","message":"Returning response","timestamp":"2026-12-06 12:00:00,668+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='278367278656080'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='278367278656416'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='278367278656752'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='278367278657088'>","status_code":201,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-06 12:00:00,668+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='278367278656080'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='278367278656752'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='278367278657088'>","cpu_ms":42.6,"wall_ms":42.6,"cpu_pct_of_allocation":691.0,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"_aws":{"Timestamp":1796558400668,"CloudWatchMetrics":[{"Namespace":"VoC","Dimensions":[["function_name","service"]],"Metrics":[{"Name":"ColdStart","Unit":"Count"}]}]},"function_name":"<MagicMock name='mock.lambda_context.function_name' id='278367278656080'>","service":"test-voc-api","ColdStart":[1.0]}
------------------------------ Captured log call -------------------------------
INFO     test-voc-api:persona_save.py:116 [PERSONA] Saving persona 1/1: bramble library persona
INFO     test-voc-api:persona_save.py:118 [PERSONA] Saved persona: bramble library persona
INFO     test-voc-api:projects_handler.py:6097 Returning response
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_persona_copy_routes_workspace.py::test_another_librarys_persona_is_not_copied_into_the_workspace[cb]
============================== 1 failed in 0.76s ===============================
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

voc-datalake/lambda/api/test/test_persona_copy_routes_workspace.py .     [100%]

============================== 1 passed in 0.89s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_persona_copy_routes_workspace.py .     [100%]

============================== 1 passed in 0.87s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_persona_copy_routes_workspace.py .     [100%]

============================== 1 passed in 0.92s ===============================
```

## Reasons

- **tests_item**: B's library persona id is not in A's library: A's editor copying it into A's project gets the persona's 404 and nothing is written.
- **real_path**: the projects API's own routes run through its Powertools app and middleware (`world(...)`, test_project_routes_workspace.py's two workspaces and the deployment in moto), with the real scope, project gate, library gate (`require_library_admin`) and copy (`shared/persona_copy.py`). The seam's `RESOLVE` is set on by the test, as the flip will set it.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected statuses, names, ids and rows are the test's literals (each scope's persona names
  it) or rows read back from the tables, not values the API computed.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/api/test/` under the testpaths, with no skip mark.
- **Re-recorded** by voc-eval/228 on voc-lead's carry of the five (7.306.00 to 7.310.00) and its landing fixes (tree 447d95b6, at 1af767042): its file or one it imports changed (S12a-2a's 409 for a request naming no workspace, and the landing's suite fixes), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/231 on voc-lead's train (7.320.00 to 7.337.01 and its landing fixes, at 3a35cad73): a file it reads changed on the train, which moved its digest. The Break, Red and Green above are this run's, the break the earlier verdict's own, applied to the file as it is now.
- **Re-recorded** by voc-eval3/1: Re-recorded at train 7's frozen f7af9095d (voc-mp-g's S7 series, 7.351.00 to 7.359.00, and its landing fixes moved this test's digest): the verdict's own break replayed on today's code, red at its assertion, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Red and Green above are this run's.
