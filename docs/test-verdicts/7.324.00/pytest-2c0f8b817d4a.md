---
item: 7.324.00
test: voc-datalake/lambda/api/test/test_deletes_workspace.py::test_a_workspace_projects_delete_removes_its_own_voice_session_rows_only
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_deletes_workspace.py::test_a_workspace_projects_delete_removes_its_own_voice_session_rows_only
```

## Break

The voice session rows' delete condition widened so it no longer requires the row to name this workspace and this project: `release_workspace_session` in `shared/voice_sessions.py` (which S4's delete calls since the carry) deletes any row a pointer names. In my scratch tree at the train's tip (c92ac348a, the same code as voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/voice_sessions.py b/voc-datalake/lambda/shared/voice_sessions.py
index babb72e4d..2c67db313 100644
--- a/voc-datalake/lambda/shared/voice_sessions.py
+++ b/voc-datalake/lambda/shared/voice_sessions.py
@@ -277,7 +277,7 @@ def release_workspace_session(table: Any, key: Mapping[str, str], project_id: st
     if set(key) != {'pk', 'sk'} or key['sk'] != SESSION_SK or not str(key['pk']).startswith(SESSION_PREFIX):
         raise ValueError('not a voice session row key')
     try:
-        table.delete_item(Key=dict(key), ConditionExpression='#ws = :ws AND project_id = :project',
+        table.delete_item(Key=dict(key), ConditionExpression='attribute_exists(pk) OR #ws = :ws OR project_id = :project',
                           ExpressionAttributeNames={'#ws': WORKSPACE_FIELD},
                           ExpressionAttributeValues={':ws': workspace.ws, ':project': project_id})
     except ClientError as error:
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
___ test_a_workspace_projects_delete_removes_its_own_voice_session_rows_only ___
voc-datalake/lambda/api/test/test_deletes_workspace.py:449: in test_a_workspace_projects_delete_removes_its_own_voice_session_rows_only
    assert {name: _item(world, row['pk'], row['sk']) for name, row in rows.items()} == {
E   AssertionError: assert {'vs-a': None...-other': None} == {'vs-a': None...cc2222', ...}}
E     
E     Omitting 1 identical items, use -vv to show
E     Differing items:
E     {'vs-other': None} != {'vs-other': {'pk': 'VOICE#vs-other', 'sk': 'SESSION', 'session_id': 'vs-other', 'project_id': 'proj_20261127090000_cccc2222', ...}}
E     {'vs-dep': None} != {'vs-dep': {'pk': 'VOICE#vs-dep', 'sk': 'SESSION', 'session_id': 'vs-dep', 'project_id': 'proj_20261127090000_aaaa0000'}}
E     {'vs-b': None} != {'vs-b': {'pk': 'VOICE#vs-b', 'sk': 'SESSION', 'session_id': 'vs-b', 'project_id': 'proj_20261127090000_aaaa0000', ...}}
E     Use -v to get more diff
----------------------------- Captured stdout call -----------------------------
{"level":"WARNING","location":"close_project_sessions:126","message":"Could not list the prioritization rows of deleted project proj_20261127090000_aaaa0000: An error occurred (ResourceNotFoundException) when calling the Query operation: Requested resource not found","timestamp":"2026-12-06 12:00:00,873+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='251324536882576'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='251324536882912'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='251324536883248'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='251324536883584'>","workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"lambda_handler:6104","message":"Returning response","timestamp":"2026-12-06 12:00:00,874+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='251324536882576'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='251324536882912'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='251324536883248'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='251324536883584'>","status_code":200,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-06 12:00:00,875+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='251324536882576'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='251324536883248'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='251324536883584'>","cpu_ms":71.9,"wall_ms":71.9,"cpu_pct_of_allocation":691.0,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"_aws":{"Timestamp":1796558400875,"CloudWatchMetrics":[{"Namespace":"VoC","Dimensions":[["function_name","service"]],"Metrics":[{"Name":"ColdStart","Unit":"Count"}]}]},"function_name":"<MagicMock name='mock.lambda_context.function_name' id='251324536882576'>","service":"test-voc-api","ColdStart":[1.0]}
------------------------------ Captured log call -------------------------------
WARNING  test-voc-api:voting_session_close.py:126 Could not list the prioritization rows of deleted project proj_20261127090000_aaaa0000: An error occurred (ResourceNotFoundException) when calling the Query operation: Requested resource not found
INFO     test-voc-api:projects_handler.py:6104 Returning response
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_deletes_workspace.py::test_a_workspace_projects_delete_removes_its_own_voice_session_rows_only
============================== 1 failed in 0.99s ===============================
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

============================== 1 passed in 0.96s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_deletes_workspace.py .                 [100%]

============================== 1 passed in 0.92s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_deletes_workspace.py .                 [100%]

============================== 1 passed in 0.95s ===============================
```

## Reasons

A workspace project's delete removes the voice session rows its pointers name only while each row names this workspace and this project: a pointer naming another workspace's or the deployment's row leaves that row. The session rows' keys name no workspace, so this condition is the isolation. Real delete path, moto. Red on the widened condition: the other scope's row is deleted.
- **Re-recorded** by voc-eval3/1: Re-recorded at train 7's frozen f7af9095d (voc-mp-g's S7 series, 7.351.00 to 7.359.00, and its landing fixes moved this test's digest): the verdict's own break replayed on today's code, red at its assertion, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 16's frozen sha (43aa2230c): the entry moved with the S7 stack's and the landing fixes' edits to its test file or the files it reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
