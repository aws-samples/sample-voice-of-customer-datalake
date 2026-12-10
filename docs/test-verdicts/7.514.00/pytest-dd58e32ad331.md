---
item: 7.514.00
test: voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py::test_another_workspaces_board_or_request_is_never_reached_through_a_slug
digest: 444ae29b2ddc654941f9021aecc0b6a73036c9dada5ee8808215392f7adaf1d3
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-g/author
sha: b00a9ee685589fdf05ad165fd31be13e3a74c596
tree: 529f652d9b572359259105d12d7c2a484ba15ca2
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h, the feedback boards' workspace form, B3c-1 (voc-mp-g's B3 design, ~/reports/voc-mp-g-b3-design.md, Q1 and Q3 as recommended; on 7.513.00): the board routes' public way into a workspace.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py::test_another_workspaces_board_or_request_is_never_reached_through_a_slug
```

## Break

(Refitted to the code as it is now, the same rule: the break's own changed lines alone, on the code as this train left it (only their context moved).) In `voc-datalake/lambda/shared/feature_boards_access.py`, `return scope_for(viewer, workspace, seeds=False,` became `return scope_for(viewer, None, seeds=False,  # voc-eval3 break`. In my scratch tree at train 37's landing commit (16f6402a9, voc-mp-work's HEAD: the frozen a4ac625fb with voc-lead's landing fix); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/feature_boards_access.py b/voc-datalake/lambda/shared/feature_boards_access.py
index 21d290215..ab6c2dfe9 100644
--- a/voc-datalake/lambda/shared/feature_boards_access.py
+++ b/voc-datalake/lambda/shared/feature_boards_access.py
@@ -195,7 +195,7 @@ def _page_scope(event: Mapping[str, Any], viewer: BoardViewer, context: Workspac
         raise NotFoundError(BOARD_NOT_FOUND)
     if not public_read:
         raise ValidationError(NOT_ON_PUBLIC_BOARD_YET, code=NOT_PER_WORKSPACE_YET_CODE)
-    return scope_for(viewer, workspace, seeds=False,
+    return scope_for(viewer, None, seeds=False,  # voc-eval3 break
                      workspace_slug=request_header(event, BOARD_WORKSPACE_HEADER) or '')
 
 
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
___ test_another_workspaces_board_or_request_is_never_reached_through_a_slug ___
voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py:121: in test_another_workspaces_board_or_request_is_never_reached_through_a_slug
    assert (status, board['board']['name']) == (200, f'{B_MARK} roadmap')
                    ^^^^^^^^^^^^^^
E   KeyError: 'board'
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"answer:444","message":"Not found: Board not found","timestamp":"2026-12-10 12:00:00,671+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='251862735629888'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='251862735630560'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='251862735630896'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='251862735631232'>","workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-10 12:00:00,672+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='251862735629888'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='251862735630896'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='251862735631232'>","cpu_ms":8.2,"wall_ms":8.2,"cpu_pct_of_allocation":691.0,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"_aws":{"Timestamp":1796904000673,"CloudWatchMetrics":[{"Namespace":"VoC","Dimensions":[["function_name","service"]],"Metrics":[{"Name":"ColdStart","Unit":"Count"}]}]},"function_name":"<MagicMock name='mock.lambda_context.function_name' id='251862735629888'>","service":"test-voc-api","ColdStart":[1.0]}
{"level":"INFO","location":"answer:444","message":"Not found: Feature request not found","timestamp":"2026-12-10 12:00:00,677+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='251862735629888'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='251862735630560'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='251862735630896'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='251862735631232'>","workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-10 12:00:00,677+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='251862735629888'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='251862735630896'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='251862735631232'>","cpu_ms":4.7,"wall_ms":4.7,"cpu_pct_of_allocation":690.9,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"answer:444","message":"Not found: Board not found","timestamp":"2026-12-10 12:00:00,687+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='251862735629888'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='251862735630560'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='251862735630896'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='251862735631232'>","workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-10 12:00:00,688+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='251862735629888'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='251862735630896'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='251862735631232'>","cpu_ms":10.0,"wall_ms":10.0,"cpu_pct_of_allocation":690.9,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9"}
{"level":"INFO","location":"answer:444","message":"Not found: Board not found","timestamp":"2026-12-10 12:00:00,691+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='251862735629888'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='251862735630560'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='251862735630896'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='251862735631232'>","workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-10 12:00:00,692+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='251862735629888'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='251862735630896'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='251862735631232'>","cpu_ms":3.7,"wall_ms":3.7,"cpu_pct_of_allocation":690.9,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9"}
------------------------------ Captured log call -------------------------------
ERROR    aws_lambda_powertools.tracing.tracer:tracer.py:720 Exception received from 'shared.feature_boards_routes.get_board_route' method
Traceback (most recent call last):
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/tracing/tracer.py", line 712, in decorate
    response = method(*args, **kwargs)
  File "<scratch>/voc-datalake/lambda/shared/feature_boards_routes.py", line 95, in get_board_route
    return {'board': _view(scope, scope.board(board_ref))}
                                  ~~~~~~~~~~~^^^^^^^^^^^
  File "<scratch>/voc-datalake/lambda/shared/feature_boards_access.py", line 143, in board
    raise NotFoundError(BOARD_NOT_FOUND)
shared.exceptions.NotFoundError: Board not found
INFO     test-voc-api:api.py:444 Not found: Board not found
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
ERROR    aws_lambda_powertools.tracing.tracer:tracer.py:720 Exception received from 'shared.feature_requests_routes.get_request' method
Traceback (most recent call last):
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/tracing/tracer.py", line 712, in decorate
    response = method(*args, **kwargs)
  File "<scratch>/voc-datalake/lambda/shared/feature_requests_routes.py", line 260, in get_request
    request, board = _scoped(scope, request_id)
                     ~~~~~~~^^^^^^^^^^^^^^^^^^^
  File "<scratch>/voc-datalake/lambda/shared/feature_requests_routes.py", line 125, in _scoped
    request = require_request(scope.table, _request_id(request_id), workspace=scope.workspace)
  File "<scratch>/voc-datalake/lambda/shared/feature_requests_store.py", line 197, in require_request
    raise NotFoundError(REQUEST_NOT_FOUND)
shared.exceptions.NotFoundError: Feature request not found
INFO     test-voc-api:api.py:444 Not found: Feature request not found
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
ERROR    aws_lambda_powertools.tracing.tracer:tracer.py:720 Exception received from 'shared.feature_boards_routes.get_board_route' method
Traceback (most recent call last):
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/tracing/tracer.py", line 712, in decorate
    response = method(*args, **kwargs)
  File "<scratch>/voc-datalake/lambda/shared/feature_boards_routes.py", line 95, in get_board_route
    return {'board': _view(scope, scope.board(board_ref))}
                                  ~~~~~~~~~~~^^^^^^^^^^^
  File "<scratch>/voc-datalake/lambda/shared/feature_boards_access.py", line 143, in board
    raise NotFoundError(BOARD_NOT_FOUND)
shared.exceptions.NotFoundError: Board not found
INFO     test-voc-api:api.py:444 Not found: Board not found
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
ERROR    aws_lambda_powertools.tracing.tracer:tracer.py:720 Exception received from 'shared.feature_boards_routes.get_board_route' method
Traceback (most recent call last):
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/tracing/tracer.py", line 712, in decorate
    response = method(*args, **kwargs)
  File "<scratch>/voc-datalake/lambda/shared/feature_boards_routes.py", line 95, in get_board_route
    return {'board': _view(scope, scope.board(board_ref))}
                                  ~~~~~~~~~~~^^^^^^^^^^^
  File "<scratch>/voc-datalake/lambda/shared/feature_boards_access.py", line 143, in board
    raise NotFoundError(BOARD_NOT_FOUND)
shared.exceptions.NotFoundError: Board not found
INFO     test-voc-api:api.py:444 Not found: Board not found
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py::test_another_workspaces_board_or_request_is_never_reached_through_a_slug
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

voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py .   [100%]

============================== 1 passed in 0.73s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py .   [100%]

============================== 1 passed in 0.74s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py .   [100%]

============================== 1 passed in 0.72s ===============================
```

## Reasons

B's ids through A's slug, and A's through B's: the one 404, though each board admits anyone (each workspace's rows are its own); through B's slug B's open board answers. Real path: the engagement API through its handler (the boards' routes, shared/feature_boards_access.py and shared/workspace_routing.py's slug guard) over moto's tables with the cross-workspace suite's two seeded workspaces; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (3 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged by another evaluator on the helper's own patch; these breaks are mine, written here on the carried code.
- **Re-recorded** by voc-eval3/1: Moved at train 38's freeze (ecf475a6b, voc-lead's CodeQL fix staged: tree 4bba21ee): train 38's test changes (7.520.00's among them) moved the digest; the test and its Break unchanged. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 39's freeze (b00a9ee68, voc-lead's landing fix staged: tree 529f652d): train 39's test changes moved the digest; the test unchanged, its Break refitted (the same changed lines; their context moved). The Break above is the recorded one, replayed; the Red and Green above are this run's.
