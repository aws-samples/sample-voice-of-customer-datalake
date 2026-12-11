---
item: 7.514.00
test: voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py::test_every_write_from_a_public_board_page_is_refused_until_f3_and_changes_nothing[own-request-edit]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py::test_every_write_from_a_public_board_page_is_refused_until_f3_and_changes_nothing[own-request-edit]'
```

## Break

(Refitted to the code as it is now, the same rule: A write from a public board page is no longer refused before it writes: the reporter's own edit (PUT /feature-requests/<id>) takes a public-read scope, updates A's request, and only then answers the page's 400 NOT_ON_PUBLIC_BOARD_YET, so the refused write changes rows (the test's own `_every_row() == before` assertion).) in place of GET-only; the break still lets a write through: the refusal skipped.) In `voc-datalake/lambda/shared/feature_boards_access.py`, `if event.get('httpMethod') != 'GET':  # every board read is a GET route` became `if False:  # voc-eval3 break`. In my scratch tree at train 37's landing commit (16f6402a9, voc-mp-work's HEAD: the frozen a4ac625fb with voc-lead's landing fix); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/feature_requests_routes.py b/voc-datalake/lambda/shared/feature_requests_routes.py
index bb5e1198a..c8fffe220 100644
--- a/voc-datalake/lambda/shared/feature_requests_routes.py
+++ b/voc-datalake/lambda/shared/feature_requests_routes.py
@@ -265,7 +265,7 @@ def get_request(request_id: str):
 @tracer.capture_method
 def put_request(request_id: str):
     """The reporter or an admin: title, description and (all of) the board's request fields."""
-    scope = _scope(write=True)
+    scope = _scope(write=True, public_read=True)  # voc-eval3 break
     request, board = _scoped(scope, request_id)
     _own_or_admin(scope.viewer, request.get('reporter_email'))
     _not_paused(board)
@@ -277,6 +277,7 @@ def put_request(request_id: str):
     if not changes:
         raise ValidationError('Nothing to update: send title, description or fields')
     updated = update_request(scope.table, request_id, changes, workspace=scope.workspace)
+    _scope(write=True)  # voc-eval3 break
     _stored(scope, updated)
     if 'fields' in changes:
         return {'request': _recomputed(scope, request_id, board)}
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_ test_every_write_from_a_public_board_page_is_refused_until_f3_and_changes_nothing[own-request-edit] _
voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py:176: in test_every_write_from_a_public_board_page_is_refused_until_f3_and_changes_nothing
    assert _every_row() == before
E   AssertionError: assert [{'table': 'r...00000a'}, ...] == [{'table': 'r...00000a'}, ...]
E     
E     At index 10 diff: {'table': 'requests', 'pk': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#FR#fr_00000000000000a1', 'sk': 'META', 'request_id': 'fr_00000000000000a1', 'board_id': 'brd_0000000a', 'title': 'Renamed', 'description': '', 'status': 'new', 'fields': {}, 'reporter_email': 'rhea@example.com', 'reporter_name': 'Rhea', 'totals': {'supporters': Decimal('1')}, 'version': Decimal('1'), 'created_at': '2026-11-01T00:00:00Z', 'updated_at': '2026-12-11T12:00:00.702562+00:00', 'gsi1pk': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#FRS', 'gsi1sk': '2026-11-01T00:00:00Z#fr_00000000000000a1'} !=...
E     
E     ...Full output truncated, use '-vv' to show
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"answer:486","message":"Validation error: Changes on a workspace's public board aren't available yet.","timestamp":"2026-12-11 12:00:00,709+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='265228228259392'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='265228228260064'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='265228228260736'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='265228228261072'>","workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-11 12:00:00,710+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='265228228259392'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='265228228260736'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='265228228261072'>","cpu_ms":20.5,"wall_ms":20.5,"cpu_pct_of_allocation":691.0,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"_aws":{"Timestamp":1796990400710,"CloudWatchMetrics":[{"Namespace":"VoC","Dimensions":[["function_name","service"]],"Metrics":[{"Name":"ColdStart","Unit":"Count"}]}]},"function_name":"<MagicMock name='mock.lambda_context.function_name' id='265228228259392'>","service":"test-voc-api","ColdStart":[1.0]}
------------------------------ Captured log call -------------------------------
ERROR    aws_lambda_powertools.tracing.tracer:tracer.py:720 Exception received from 'shared.feature_requests_routes.put_request' method
Traceback (most recent call last):
    response = method(*args, **kwargs)
  File "<scratch>/voc-datalake/lambda/shared/feature_requests_routes.py", line 280, in put_request
    _scope(write=True)  # voc-eval3 break
    ~~~~~~^^^^^^^^^^^^
  File "<scratch>/voc-datalake/lambda/shared/feature_requests_routes.py", line 97, in _scope
    return scope_in(event, context, public_read=public_read)
  File "<scratch>/voc-datalake/lambda/shared/feature_boards_access.py", line 215, in scope_in
    return _page_scope(event, viewer, context, public_read=public_read)
  File "<scratch>/voc-datalake/lambda/shared/feature_boards_access.py", line 199, in _page_scope
    raise ValidationError(NOT_ON_PUBLIC_BOARD_YET, code=NOT_PER_WORKSPACE_YET_CODE)
shared.exceptions.ValidationError: Changes on a workspace's public board aren't available yet.
INFO     test-voc-api:api.py:486 Validation error: Changes on a workspace's public board aren't available yet.
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py::test_every_write_from_a_public_board_page_is_refused_until_f3_and_changes_nothing[own-request-edit]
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

voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py .   [100%]

============================== 1 passed in 0.79s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py .   [100%]

============================== 1 passed in 0.79s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py .   [100%]

============================== 1 passed in 0.77s ===============================
```

## Reasons

Reads only: the reporter's own edits too, which the deployment's boards allow her; A's request unchanged. This case: `own-request-edit`. Real path: the engagement API through its handler (the boards' routes, shared/feature_boards_access.py and shared/workspace_routing.py's slug guard) over moto's tables with the cross-workspace suite's two seeded workspaces; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (7 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged by another evaluator on the helper's own patch; these breaks are mine, written here on the carried code.
- **Re-recorded** by voc-eval3/1: Moved at train 38's freeze (ecf475a6b, voc-lead's CodeQL fix staged: tree 4bba21ee): train 38's test changes (7.520.00's among them) moved the digest; the test and its Break unchanged. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 39's freeze (b00a9ee68, voc-lead's landing fix staged: tree 529f652d): 7.536.00 changed the code around the Break; the test unchanged, its Break refitted by hand to the same rule. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 44's freeze (3fe4e1720): train 44's test changes moved the digest; the test and its Break unchanged. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): the replayed Break crashed before the test's own assertion (voc-lead 07:46); the test unchanged, its Break refitted by hand to the same rule, red at its own assertion, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
