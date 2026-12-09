---
item: 7.455.00
test: voc-datalake/lambda/api/test/test_feature_boards_workspace_routes.py::test_a_new_request_or_support_is_refused_in_a_workspace_and_stores_nothing_the_deployments_as_before
digest: e073cbfc87a87990bfdc1d09d15f6fc83b2f29bd2f87615d83b5fe301fed5216
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-g/author
sha: 07e3d7e4e7f261809d503767955457a370dd4239
tree: 5f4804ab825faa83421cbbd97a6b4482f40a01e1
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h, the feedback boards' workspace form, B2a (voc-mp-g's design, voc-lead.md 21:15 and 00:09): the boards' and requests' routes act in the request's workspace, the engagement API's first routes to.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_feature_boards_workspace_routes.py::test_a_new_request_or_support_is_refused_in_a_workspace_and_stores_nothing_the_deployments_as_before
```

## Break

In `voc-datalake/lambda/shared/feature_requests_routes.py`, `refuse_filing_in_workspace(scope)` became `refuse_filing_in_workspace(scope)  # voc-eval break`. In my scratch tree at train 28's frozen sha (f8fa1920e, voc-mp-work's HEAD with voc-lead's four landing fixes staged, tree b769940a); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/feature_requests_routes.py b/voc-datalake/lambda/shared/feature_requests_routes.py
index 83345ab4b..ec50f1708 100644
--- a/voc-datalake/lambda/shared/feature_requests_routes.py
+++ b/voc-datalake/lambda/shared/feature_requests_routes.py
@@ -241,7 +241,6 @@ def post_request():
     body = json_object_body(app)
     board = scope.board(body.get('board'))
     _open(board)
-    refuse_filing_in_workspace(scope)
     text = request_text(body, partial=False, description_required=description_required(board))
     values = field_values(board, 'request', body)
     name = poster_name(body) or viewer.name
@@ -250,6 +249,7 @@ def post_request():
     status = statuses_of(board)[0]['key']
     meta, sup = create_request(scope.table, board, {**text, 'status': status, 'fields': values}, support,
                                (viewer.email, name), workspace=scope.workspace)
+    refuse_filing_in_workspace(scope)  # voc-eval break
     _stored(scope, meta, sup)
     logger.info('Feature request created', extra={'request_id': meta['request_id'], 'board_id': board['board_id'],
                                                    'pool': viewer.pool})
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_ test_a_new_request_or_support_is_refused_in_a_workspace_and_stores_nothing_the_deployments_as_before _
voc-datalake/lambda/api/test/test_feature_boards_workspace_routes.py:73: in test_a_new_request_or_support_is_refused_in_a_workspace_and_stores_nothing_the_deployments_as_before
    assert after['requests'] == before['requests']
E   AssertionError: assert [{'request_id...on': '', ...}] == [{'request_id...on': '', ...}]
E     
E     At index 0 diff: {'request_id': 'fr_1df7718d386d2ba6', 'title': 'Dark mode', 'description': 'Please', 'status': 'new', 'fields': {}, 'board_id': 'brd_0000000a', 'reporter_email': 'ada@example.com', 'reporter_name': '', 'created_at': '2026-12-09T12:00:00.624592+00:00', 'updated_at': '2026-12-09T12:00:00.624592+00:00', 'totals': {'supporters': 1}} != {'request_id': 'fr_00000000000000a1', 'board_id': 'brd_0000000a', 'title': 'alderbrook offline mode', 'description': '', 'status': 'new', 'fields': {}, 'reporter_email': 'rhea@example.com', 'reporter_name': 'Rhea', 'totals': ...
E     
E     ...Full output truncated, use '-vv' to show
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-09 12:00:00,617+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='281199720225424'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='281199720226096'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='281199720226432'>","cpu_ms":63.3,"wall_ms":63.3,"cpu_pct_of_allocation":690.6,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"_aws":{"Timestamp":1796817600617,"CloudWatchMetrics":[{"Namespace":"VoC","Dimensions":[["function_name","service"]],"Metrics":[{"Name":"ColdStart","Unit":"Count"}]}]},"function_name":"<MagicMock name='mock.lambda_context.function_name' id='281199720225424'>","service":"test-voc-api","ColdStart":[1.0]}
{"level":"INFO","location":"answer:442","message":"Validation error: New requests and +1s aren't available in a workspace yet: they will be once an erasure by email reaches a workspace's boards.","timestamp":"2026-12-09 12:00:00,630+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='281199720225424'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='281199720225760'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='281199720226096'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='281199720226432'>","workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-09 12:00:00,631+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='281199720225424'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='281199720226096'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='281199720226432'>","cpu_ms":13.4,"wall_ms":13.5,"cpu_pct_of_allocation":690.6,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"answer:442","message":"Validation error: New requests and +1s aren't available in a workspace yet: they will be once an erasure by email reaches a workspace's boards.","timestamp":"2026-12-09 12:00:00,640+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='281199720225424'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='281199720225760'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='281199720226096'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='281199720226432'>","workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-09 12:00:00,640+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='281199720225424'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='281199720226096'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='281199720226432'>","cpu_ms":9.1,"wall_ms":9.1,"cpu_pct_of_allocation":690.9,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-09 12:00:00,647+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='281199720225424'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='281199720226096'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='281199720226432'>","cpu_ms":7.1,"wall_ms":7.1,"cpu_pct_of_allocation":690.9,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
------------------------------ Captured log call -------------------------------
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
ERROR    aws_lambda_powertools.tracing.tracer:tracer.py:720 Exception received from 'shared.feature_requests_routes.post_request' method
Traceback (most recent call last):
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/tracing/tracer.py", line 712, in decorate
    response = method(*args, **kwargs)
  File "<scratch>/voc-datalake/lambda/shared/feature_requests_routes.py", line 252, in post_request
    refuse_filing_in_workspace(scope)  # voc-eval break
    ~~~~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^
  File "<scratch>/voc-datalake/lambda/shared/feature_boards_access.py", line 178, in refuse_filing_in_workspace
    raise ValidationError(NOT_FILED_IN_WORKSPACE_YET, code=NOT_PER_WORKSPACE_YET_CODE)
shared.exceptions.ValidationError: New requests and +1s aren't available in a workspace yet: they will be once an erasure by email reaches a workspace's boards.
INFO     test-voc-api:api.py:442 Validation error: New requests and +1s aren't available in a workspace yet: they will be once an erasure by email reaches a workspace's boards.
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
ERROR    aws_lambda_powertools.tracing.tracer:tracer.py:720 Exception received from 'shared.feature_requests_routes.post_support' method
Traceback (most recent call last):
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/tracing/tracer.py", line 712, in decorate
    response = method(*args, **kwargs)
  File "<scratch>/voc-datalake/lambda/shared/feature_requests_routes.py", line 324, in post_support
    refuse_filing_in_workspace(scope)
    ~~~~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^
  File "<scratch>/voc-datalake/lambda/shared/feature_boards_access.py", line 178, in refuse_filing_in_workspace
    raise ValidationError(NOT_FILED_IN_WORKSPACE_YET, code=NOT_PER_WORKSPACE_YET_CODE)
shared.exceptions.ValidationError: New requests and +1s aren't available in a workspace yet: they will be once an erasure by email reaches a workspace's boards.
INFO     test-voc-api:api.py:442 Validation error: New requests and +1s aren't available in a workspace yet: they will be once an erasure by email reaches a workspace's boards.
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_feature_boards_workspace_routes.py::test_a_new_request_or_support_is_refused_in_a_workspace_and_stores_nothing_the_deployments_as_before
============================== 1 failed in 0.74s ===============================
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

voc-datalake/lambda/api/test/test_feature_boards_workspace_routes.py .   [100%]

============================== 1 passed in 0.73s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_feature_boards_workspace_routes.py .   [100%]

============================== 1 passed in 0.73s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_feature_boards_workspace_routes.py .   [100%]

============================== 1 passed in 0.80s ===============================
```

## Reasons

They hold the person's address and name, which an erasure by email does not reach in a workspace before B4 (tenet D5): refused there once the board or request is found; the deployment's stored and enriched as before. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 07:0x and 10:2x (12-08) lines and voc-eval's B2a in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: train 32's frozen sha (07e3d7e4e, nothing staged): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 32's frozen sha (07e3d7e4e) with voc-lead's landing fixes staged (tree 5f4804ab): the entry moved with the staged test helper (cross_workspace_worlds.py, 04:44) its test loads The Break above is the recorded one, replayed; the Red and Green above are this run's.
