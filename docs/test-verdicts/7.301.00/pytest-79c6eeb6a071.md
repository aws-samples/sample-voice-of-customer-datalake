---
item: 7.301.00
test: voc-datalake/lambda/api/test/test_ballots_routes_workspace.py::test_bs_session_under_as_header_is_refused_as_a_session_that_exists_nowhere[close]
digest: efdb36a06ba5b73945b5cb82048c337401b8b3681939082f7c5872c7c5c607a1
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-j/author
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

The room votes per workspace (area 5, V1), behind the projects seam.
- A room vote scores one board: the deployment's (`PRIORITIZATION`) or a workspace's own (`WS#{ws}#PRIORITIZATION`).
  Its session, the row's pointer and its ballots are rows of that board's scope, and its scoring setup is that
  board's.
- The facilitator routes (open, find, status, close) take their workspace from the projects seam and are gated on the
  row's project there.
- The public routes (a phone's config and submit) never read a header. A vote opened in a workspace writes a routing
  row, `VOTE#{id}` / `META`, before the session, expiring with it, and the phone's id finds its workspace only
  through it. A route to a workspace that is not active answers as an unknown session.
- A row's or a project's delete closes its own board's votes only.
- With the seam off (`RESOLVE` off, as in production until the flip) every facilitator request is the deployment's,
  whatever the header, as before.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_ballots_routes_workspace.py::test_bs_session_under_as_header_is_refused_as_a_session_that_exists_nowhere[close]'
```

Every run below is this command, run from the root of a scratch tree checked out at d1d9b550a (the carry's base) whose
files were made equal to the carry's staged tree 50439859 (V1, first judged on 8d7e16989
with its own staged tree 4a37efaa), file by file from its index. `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was
added to show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

The facilitator routes find a session through its routing row when the request's scope has none, the session's project gate is skipped, and the close acts on the routed board. In the scratch tree.

```diff
diff --git a/voc-datalake/lambda/api/ballots_handler.py b/voc-datalake/lambda/api/ballots_handler.py
--- a/voc-datalake/lambda/api/ballots_handler.py
+++ b/voc-datalake/lambda/api/ballots_handler.py
@@ -1044,10 +1044,10 @@
     validated = _validated_session_id(session_id)
     if not validated:
         raise NotFoundError('Voting session not found')
-    item = _load_session(validated, scope.workspace)
+    item = _load_session(validated, scope.workspace) or _public_session(validated)[0]
     if not item:
         raise NotFoundError('Voting session not found')
-    _require_session_project_level(item, level, scope=scope)
+    pass  # (the gate skipped)
     return validated, item
 
 
@@ -1086,7 +1086,7 @@
     now = _now()
     try:
         response = _table().update_item(
-            Key=session_key(validated, workspace=scope.workspace),
+            Key=session_key(validated, workspace=_public_session(validated)[1]),
             UpdateExpression='SET #status = :closed, closed_at = :now, updated_at = :now',
             ConditionExpression='attribute_exists(sk)',
             ExpressionAttributeNames={'#status': 'status'},
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_ test_bs_session_under_as_header_is_refused_as_a_session_that_exists_nowhere[close] _
voc-datalake/lambda/api/test/test_ballots_routes_workspace.py:189: in test_bs_session_under_as_header_is_refused_as_a_session_that_exists_nowhere
    assert ask(b_session) == ask(SESSION_UNKNOWN)
E   AssertionError: assert (200, {'succe...losed', ...}}) == (404, {'succe...n not found'})
E     
E     At index 0 diff: 200 != 404
E     Use -v to get more diff
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"create_voting_session:1012","message":"Opened voting session vs_18dd2fc2... for row row-bramblewood","timestamp":"2026-12-06 12:00:00,707+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='268164494801424'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='268164494801760'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='268164494802096'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='268164494802432'>","workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-06 12:00:00,708+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='268164494801424'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='268164494802096'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='268164494802432'>","cpu_ms":13.7,"wall_ms":13.7,"cpu_pct_of_allocation":691.0,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9"}
{"_aws":{"Timestamp":1796558400709,"CloudWatchMetrics":[{"Namespace":"VoC","Dimensions":[["function_name","service"]],"Metrics":[{"Name":"ColdStart","Unit":"Count"}]}]},"function_name":"<MagicMock name='mock.lambda_context.function_name' id='268164494801424'>","service":"test-voc-api","ColdStart":[1.0]}
{"level":"INFO","location":"close_voting_session:1105","message":"Closed voting session vs_18dd2fc2...","timestamp":"2026-12-06 12:00:00,727+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='268164494801424'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='268164494801760'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='268164494802096'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='268164494802432'>","workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-06 12:00:00,728+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='268164494801424'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='268164494802096'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='268164494802432'>","cpu_ms":15.1,"wall_ms":15.1,"cpu_pct_of_allocation":691.0,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"answer:442","message":"Not found: Voting session not found","timestamp":"2026-12-06 12:00:00,734+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='268164494801424'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='268164494801760'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='268164494802096'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='268164494802432'>","workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-06 12:00:00,734+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='268164494801424'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='268164494802096'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='268164494802432'>","cpu_ms":6.0,"wall_ms":6.0,"cpu_pct_of_allocation":690.9,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
------------------------------ Captured log call -------------------------------
INFO     test-voc-api:ballots_handler.py:1012 Opened voting session vs_18dd2fc2... for row row-bramblewood
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
INFO     test-voc-api:ballots_handler.py:1105 Closed voting session vs_18dd2fc2...
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
ERROR    aws_lambda_powertools.tracing.tracer:tracer.py:720 Exception received from 'ballots_handler.close_voting_session' method
Traceback (most recent call last):
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/tracing/tracer.py", line 712, in decorate
    response = method(*args, **kwargs)
  File "<scratch>/voc-datalake/lambda/api/ballots_handler.py", line 1085, in close_voting_session
    validated, _item = _gated_session(session_id, project_access.LEVEL_EDIT, scope)
                       ~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<scratch>/voc-datalake/lambda/api/ballots_handler.py", line 1049, in _gated_session
    raise NotFoundError('Voting session not found')
shared.exceptions.NotFoundError: Voting session not found
INFO     test-voc-api:api.py:442 Not found: Voting session not found
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_ballots_routes_workspace.py::test_bs_session_under_as_header_is_refused_as_a_session_that_exists_nowhere[close]
============================== 1 failed in 0.83s ===============================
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

voc-datalake/lambda/api/test/test_ballots_routes_workspace.py .          [100%]

============================== 1 passed in 0.79s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_ballots_routes_workspace.py .          [100%]

============================== 1 passed in 0.79s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_ballots_routes_workspace.py .          [100%]

============================== 1 passed in 0.79s ===============================
```

## Reasons

- **tests_item**: closing B's session under A's header, as A's admin, answers exactly what an id that exists nowhere does, a 404, changes no row, and B's session stays open.
- **real_path**: the ballots API's own routes run through its Powertools app (`workspace_route_call`) over moto's voc-aggregates, projects and workspaces tables (test_project_routes_workspace.py's world: workspaces A and B, a project in each and one of the deployment's), with the handler's own seam, project gate, routing row (`shared/workspace_routing.py`) and session keys (`shared/voting_session_close.py`). The seam's `RESOLVE` is set on by the test, as the flip will set it.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red). Two walls hold here, each alone: the session's lookup in the request's scope, and the session's project gate in that workspace. With only the lookup broken (a session found through its route) the test stays green, because the gate refuses B's project inside A; the break above breaks both.
- **not_tautology**: the expected statuses, keys, boards and counts are the test's literals (each board's row names
  its scope) or rows read back from the tables, not values the handler computed.
- **stable_3x**: three green runs, each alone. No sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/api/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree 3ae5d0e2 at bd21202f1 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/228 on voc-lead's carry of the five (7.306.00 to 7.310.00) and its landing fixes (tree 447d95b6, at 1af767042): its file or one it imports changed (S12a-2a's 409 for a request naming no workspace, and the landing's suite fixes), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/231 on voc-lead's train (7.320.00 to 7.337.01 and its landing fixes, at 3a35cad73): a file it reads changed on the train, which moved its digest. The Break, Red and Green above are this run's, the break the earlier verdict's own, applied to the file as it is now.
- **Re-recorded** by voc-eval3/1: Re-recorded at train 7's frozen f7af9095d (voc-mp-g's S7 series, 7.351.00 to 7.359.00, and its landing fixes moved this test's digest): the verdict's own break replayed on today's code, red at its assertion, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 16's frozen sha (43aa2230c): the entry moved with the S7 stack's and the landing fixes' edits to its test file or the files it reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
