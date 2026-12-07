---
item: 7.324.00
test: voc-datalake/lambda/api/test/test_deletes_workspace.py::test_a_workspace_projects_delete_removes_its_workspaces_rows_objects_links_threads_and_jobs_only
digest: c25990f24c7977043b0081cc9a7c157fde12f1db36f1474812baa344a9a1efe1
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-e/author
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

A project's delete takes its workspace through the projects seam (3h-S4 part 2): with the switch on, `DELETE /projects/{id}` in a workspace deletes that workspace's own project rows, objects, review links, comment threads, voice session rows and job rows, and no other scope's; with the switch off (every deployment until the flip) every delete is the deployment's, as before.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_deletes_workspace.py::test_a_workspace_projects_delete_removes_its_workspaces_rows_objects_links_threads_and_jobs_only
```

## Break

The workspace's prototype objects swept under the deployment's prefix: `_sweep_project_objects` in `api/projects.py` passes `workspace=None` to `prototype_project_prefix`. In my scratch tree at the train's tip (c92ac348a, the same code as voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/api/projects.py b/voc-datalake/lambda/api/projects.py
index 9b6802930..3560a2450 100644
--- a/voc-datalake/lambda/api/projects.py
+++ b/voc-datalake/lambda/api/projects.py
@@ -1582,7 +1582,7 @@ def _sweep_project_objects(project_id: str, persona_ids: list[str], *, workspace
             extra={'project_id': project_id},
         )
         return
-    _delete_objects_under_prefix(project_id, bucket, prototype_project_prefix(project_id, workspace=workspace))
+    _delete_objects_under_prefix(project_id, bucket, prototype_project_prefix(project_id, workspace=None))
     _delete_objects_under_prefix(project_id, bucket, product_docs_project_prefix(project_id, workspace=workspace))
     _delete_project_avatar_objects(project_id, bucket, persona_ids, workspace=workspace)
 
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_ test_a_workspace_projects_delete_removes_its_workspaces_rows_objects_links_threads_and_jobs_only _
voc-datalake/lambda/api/test/test_deletes_workspace.py:326: in test_a_workspace_projects_delete_removes_its_workspaces_rows_objects_links_threads_and_jobs_only
    assert _keys(bucket) == other_keys
E   AssertionError: assert ['avatars/pe1...0000/v1.html'] == ['avatars/pe1...0000/v1.html']
E     
E     At index 2 diff: 'ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8/prototypes/proj_20261127090000_aaaa0000/v1.html' != 'prototypes/proj_20261127090000_aaaa0000/v1.html'
E     Use -v to get more diff
----------------------------- Captured stdout call -----------------------------
{"level":"WARNING","location":"close_project_sessions:126","message":"Could not list the prioritization rows of deleted project proj_20261127090000_aaaa0000: An error occurred (ResourceNotFoundException) when calling the Query operation: Requested resource not found","timestamp":"2026-12-06 12:00:00,923+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='249985222792864'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='249985222789504'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='249985222788832'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='249985222793200'>","workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"lambda_handler:6104","message":"Returning response","timestamp":"2026-12-06 12:00:00,925+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='249985222792864'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='249985222789504'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='249985222788832'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='249985222793200'>","status_code":200,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-06 12:00:00,925+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='249985222792864'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='249985222788832'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='249985222793200'>","cpu_ms":76.8,"wall_ms":76.8,"cpu_pct_of_allocation":690.9,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"_aws":{"Timestamp":1796558400925,"CloudWatchMetrics":[{"Namespace":"VoC","Dimensions":[["function_name","service"]],"Metrics":[{"Name":"ColdStart","Unit":"Count"}]}]},"function_name":"<MagicMock name='mock.lambda_context.function_name' id='249985222792864'>","service":"test-voc-api","ColdStart":[1.0]}
------------------------------ Captured log call -------------------------------
WARNING  test-voc-api:voting_session_close.py:126 Could not list the prioritization rows of deleted project proj_20261127090000_aaaa0000: An error occurred (ResourceNotFoundException) when calling the Query operation: Requested resource not found
INFO     test-voc-api:projects_handler.py:6104 Returning response
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_deletes_workspace.py::test_a_workspace_projects_delete_removes_its_workspaces_rows_objects_links_threads_and_jobs_only
============================== 1 failed in 1.05s ===============================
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

voc-datalake/lambda/api/test/test_deletes_workspace.py .                 [100%]

============================== 1 passed in 1.03s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_deletes_workspace.py .                 [100%]

============================== 1 passed in 0.99s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_deletes_workspace.py .                 [100%]

============================== 1 passed in 1.01s ===============================
```

## Reasons

The cross-workspace case of the slice: a project of the same id in workspace A, workspace B and the deployment, each with rows, objects, links, threads and jobs; A's admin deletes A's. Through the real handler, seam on, moto's tables and S3 (the store edges), it asserts A's are gone and every row and object of B and of the deployment is still there. The expected keys are the ones the test wrote. Red on the objects break: A's prototype objects stay (the sweep went to the deployment's prefix). (Lighter evaluation, plumbing: one of two spot-checks; every isolation break of the slice was red in its own tests, voc-eval3's 10:31 and 11:05 lines.)
- **Re-recorded** by voc-eval3/1: Re-recorded at train 7's frozen f7af9095d (voc-mp-g's S7 series, 7.351.00 to 7.359.00, and its landing fixes moved this test's digest): the verdict's own break replayed on today's code, red at its assertion, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 16's frozen sha (43aa2230c): the entry moved with the S7 stack's and the landing fixes' edits to its test file or the files it reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
