---
item: 7.514.00
test: voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py::test_a_visitors_read_never_seeds_a_workspaces_boards
digest: 7ab31e793c93a140c2ef1cf9bea213471f31497b54b434de6162ddc32b6de5d1
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-g/author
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

3h, the feedback boards' workspace form, B3c-1 (voc-mp-g's B3 design, ~/reports/voc-mp-g-b3-design.md, Q1 and Q3 as recommended; on 7.513.00): the board routes' public way into a workspace.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py::test_a_visitors_read_never_seeds_a_workspaces_boards
```

## Break

(Refitted to the code as it is now, the same rule: the break's own changed lines alone, on the code as this train left it (only their context moved).) In `voc-datalake/lambda/shared/feature_boards_access.py`, `return scope_for(viewer, workspace, seeds=False,` became `return scope_for(viewer, workspace, seeds=True,  # voc-eval3 break`. In my scratch tree at train 37's landing commit (16f6402a9, voc-mp-work's HEAD: the frozen a4ac625fb with voc-lead's landing fix); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/feature_boards_access.py b/voc-datalake/lambda/shared/feature_boards_access.py
index 21d290215..34f51f157 100644
--- a/voc-datalake/lambda/shared/feature_boards_access.py
+++ b/voc-datalake/lambda/shared/feature_boards_access.py
@@ -195,7 +195,7 @@ def _page_scope(event: Mapping[str, Any], viewer: BoardViewer, context: Workspac
         raise NotFoundError(BOARD_NOT_FOUND)
     if not public_read:
         raise ValidationError(NOT_ON_PUBLIC_BOARD_YET, code=NOT_PER_WORKSPACE_YET_CODE)
-    return scope_for(viewer, workspace, seeds=False,
+    return scope_for(viewer, workspace, seeds=True,  # voc-eval3 break
                      workspace_slug=request_header(event, BOARD_WORKSPACE_HEADER) or '')
 
 
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_____________ test_a_visitors_read_never_seeds_a_workspaces_boards _____________
voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py:221: in test_a_visitors_read_never_seeds_a_workspaces_boards
    assert written == []
E   AssertionError: assert [{'pk': 'WS#w...: False, ...}] == []
E     
E     Left contains 4 more items, first extra item: {'pk': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7DE#BOARD#brd_sales', 'sk': 'META', 'board_id': 'brd_sales', 'slug': 'sales-feature-requests', ...}
E     Use -v to get more diff
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-11 12:00:00,622+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='265243154608352'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='265243154609360'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='265243154609696'>","cpu_ms":22.3,"wall_ms":22.3,"cpu_pct_of_allocation":691.0,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7DE"}
{"_aws":{"Timestamp":1796990400623,"CloudWatchMetrics":[{"Namespace":"VoC","Dimensions":[["function_name","service"]],"Metrics":[{"Name":"ColdStart","Unit":"Count"}]}]},"function_name":"<MagicMock name='mock.lambda_context.function_name' id='265243154608352'>","service":"test-voc-api","ColdStart":[1.0]}
{"level":"INFO","location":"answer:486","message":"Not found: Board not found","timestamp":"2026-12-11 12:00:00,631+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='265243154608352'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='265243154608688'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='265243154609360'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='265243154609696'>","workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7DE"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-11 12:00:00,631+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='265243154608352'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='265243154609360'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='265243154609696'>","cpu_ms":8.6,"wall_ms":8.6,"cpu_pct_of_allocation":690.9,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7DE"}
------------------------------ Captured log call -------------------------------
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
ERROR    aws_lambda_powertools.tracing.tracer:tracer.py:720 Exception received from 'shared.feature_requests_routes.get_requests' method
Traceback (most recent call last):
    response = method(*args, **kwargs)
  File "<scratch>/voc-datalake/lambda/shared/feature_requests_routes.py", line 225, in get_requests
    board = scope.board((app.current_event.query_string_parameters or {}).get('board'))
  File "<scratch>/voc-datalake/lambda/shared/feature_boards_access.py", line 145, in board
    raise NotFoundError(BOARD_NOT_FOUND)
shared.exceptions.NotFoundError: Board not found
INFO     test-voc-api:api.py:486 Not found: Board not found
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py::test_a_visitors_read_never_seeds_a_workspaces_boards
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

voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py .   [100%]

============================== 1 passed in 0.70s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py .   [100%]

============================== 1 passed in 0.70s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py .   [100%]

============================== 1 passed in 0.71s ===============================
```

## Reasons

A non-member's call writes nothing there: no board, so the listing is empty and the default board is the one 404; the workspace's partition stays empty (no Sales board, slug guard, seeded marker or audience row). Real path: the engagement API through its handler (the boards' routes, shared/feature_boards_access.py and shared/workspace_routing.py's slug guard) over moto's tables with the cross-workspace suite's two seeded workspaces; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged by another evaluator on the helper's own patch; these breaks are mine, written here on the carried code.
- **Re-recorded** by voc-eval3/1: Moved at train 38's freeze (ecf475a6b, voc-lead's CodeQL fix staged: tree 4bba21ee): train 38's test changes (7.520.00's among them) moved the digest; the test and its Break unchanged. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 39's freeze (b00a9ee68, voc-lead's landing fix staged: tree 529f652d): train 39's test changes moved the digest; the test unchanged, its Break refitted (the same changed lines; their context moved). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 44's freeze (3fe4e1720): train 44's test changes moved the digest; the test and its Break unchanged. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
