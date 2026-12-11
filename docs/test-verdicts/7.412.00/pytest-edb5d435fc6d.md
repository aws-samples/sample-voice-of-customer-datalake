---
item: 7.412.00
test: voc-datalake/lambda/api/test/test_project_routes_workspace.py::test_an_edit_never_relinks_a_project_that_is_not_its_own[another-workspaces-project]
digest: 04e734dc7c0ef4ea5ec9a1134b5557db1f3bb3eae16fe03fd72f9f732595313f
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-c/author
sha: 688a5a0a4dc7564504f96338befcc35e1d51dfd1
tree: a543effef35e2650fe5631fe1cc747d900fbf677
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The voc-projects wave's P5, a blocker of the flip: the Documents Library links a workspace's own projects once the projects' switch is on.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_project_routes_workspace.py::test_an_edit_never_relinks_a_project_that_is_not_its_own[another-workspaces-project]'
```

## Break

In `voc-datalake/lambda/shared/library_routes.py`, `_check_project(validated_text(body.get('project_id'), 'project_id', 128), context, caller)` became `validated_text(body.get('project_id'), 'project_id', 128)  # voc-eval3 break`. In my scratch tree at train 20's frozen sha (23b785e67) with the two staged landing fixes' files copied in from voc-mp-work's index (the tree above, a3dcd59f); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/library_routes.py b/voc-datalake/lambda/shared/library_routes.py
index c3ab26724..ea5ff56d4 100644
--- a/voc-datalake/lambda/shared/library_routes.py
+++ b/voc-datalake/lambda/shared/library_routes.py
@@ -386,7 +386,7 @@ def update_library_item(item_id: str):
     item = store.require_item(_table(), scope, item_id, consistent=True)
     body = json_object_body(app)
     if 'project_id' in body:
-        _check_project(validated_text(body.get('project_id'), 'project_id', 128), context, caller)
+        validated_text(body.get('project_id'), 'project_id', 128)  # voc-eval3 break
     return {'item': store.public_view(store.update_item(_table(), scope, item, body, _actor(caller)))}
 
 
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_ test_an_edit_never_relinks_a_project_that_is_not_its_own[another-workspaces-project] _
voc-datalake/lambda/api/test/test_project_routes_workspace.py:333: in test_an_edit_never_relinks_a_project_that_is_not_its_own
    assert nowhere[0] == 404, nowhere
E   AssertionError: (200, {'item': {'item_id': 'lib_20261211120000_f35f96a2', 'title': 'notes', 'slug': 'notes', 'source': '', ...}})
E   assert 200 == 404
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"lambda_handler:6104","message":"Returning response","timestamp":"2026-12-11 12:00:00,672+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='258475693226512'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='258475693226848'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='258475693227184'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='258475693227520'>","status_code":201,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-11 12:00:00,672+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='258475693226512'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='258475693227184'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='258475693227520'>","cpu_ms":27.2,"wall_ms":27.2,"cpu_pct_of_allocation":691.0,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"_aws":{"Timestamp":1796990400672,"CloudWatchMetrics":[{"Namespace":"VoC","Dimensions":[["function_name","service"]],"Metrics":[{"Name":"ColdStart","Unit":"Count"}]}]},"function_name":"<MagicMock name='mock.lambda_context.function_name' id='258475693226512'>","service":"test-voc-api","ColdStart":[1.0]}
{"level":"INFO","location":"lambda_handler:6104","message":"Returning response","timestamp":"2026-12-11 12:00:00,681+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='258475693226512'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='258475693226848'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='258475693227184'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='258475693227520'>","status_code":200,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-11 12:00:00,682+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='258475693226512'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='258475693227184'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='258475693227520'>","cpu_ms":8.9,"wall_ms":8.9,"cpu_pct_of_allocation":690.9,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
------------------------------ Captured log call -------------------------------
INFO     test-voc-api:projects_handler.py:6104 Returning response
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
INFO     test-voc-api:projects_handler.py:6104 Returning response
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_project_routes_workspace.py::test_an_edit_never_relinks_a_project_that_is_not_its_own[another-workspaces-project]
============================== 1 failed in 0.79s ===============================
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

voc-datalake/lambda/api/test/test_project_routes_workspace.py .          [100%]

============================== 1 passed in 0.96s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_project_routes_workspace.py .          [100%]

============================== 1 passed in 0.79s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_project_routes_workspace.py .          [100%]

============================== 1 passed in 0.77s ===============================
```

## Reasons

The edit's link is decided as the create's: the one 404, and the item as it was. This case: `another-workspaces-project`. Real path: the Documents Library's routes through the API's handler (shared/library_routes.py) over moto's tables, the projects' switch on or off as each case sets it; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's rebuilt commit and its carries (voc-eval3's lines in voc-lead.md, 12-06 14:35 to 12-07 06:59) and run again here.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
