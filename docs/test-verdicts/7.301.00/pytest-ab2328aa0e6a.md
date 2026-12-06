---
item: 7.301.00
test: voc-datalake/lambda/api/test/test_board_routes_workspace.py::test_a_workspace_rows_delete_closes_its_own_room_vote
digest: 4be9cb9026a16e737ae4c1e4ccf0325b308e7cc74be0aee559519148c8ecf321
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-j/author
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_board_routes_workspace.py::test_a_workspace_rows_delete_closes_its_own_room_vote
```

Every run below is this command, run from the root of a scratch tree checked out at d1d9b550a (the carry's base) whose
files were made equal to the carry's staged tree 50439859 (V1, first judged on 8d7e16989
with its own staged tree 4a37efaa), file by file from its index. `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was
added to show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

A row's delete closes the deployment's vote of that row id, whatever the request's scope. In the scratch tree.

```diff
diff --git a/voc-datalake/lambda/api/projects_handler.py b/voc-datalake/lambda/api/projects_handler.py
--- a/voc-datalake/lambda/api/projects_handler.py
+++ b/voc-datalake/lambda/api/projects_handler.py
@@ -4120,7 +4120,7 @@
     _transact_delete_row(table, row, path_row_id, ballot_sks, sibling_sk)
     # Its open room vote ends with it (best effort, `shared.voting_session_close`), on this row's own board: a
     # workspace's row id never closes the deployment's vote of the same id, nor the other way round.
-    close_row_sessions(table, [path_row_id], workspace=_request_scope().workspace)
+    close_row_sessions(table, [path_row_id], workspace=None)
     # THE ONLY TRACE A COMPLETED DELETE LEAVES. `ballots_deleted` is evidence only in
     # the caller's own response body, and every ballot removed here is a durable
     # decision record — so an operator asked "where did the team's score go?" has
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
____________ test_a_workspace_rows_delete_closes_its_own_room_vote _____________
voc-datalake/lambda/api/test/test_board_routes_workspace.py:353: in test_a_workspace_rows_delete_closes_its_own_room_vote
    assert _session(world, 'vs_a', WorkspaceScope(WS_A))['status'] == 'closed'
E   AssertionError: assert 'open' == 'closed'
E     
E     - closed
E     + open
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"lambda_handler:6097","message":"Returning response","timestamp":"2026-12-06 12:00:00,712+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='271260945123040'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='271260945123376'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='271260945123712'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='271260945124048'>","status_code":200,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-06 12:00:00,713+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='271260945123040'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='271260945123712'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='271260945124048'>","cpu_ms":13.6,"wall_ms":13.6,"cpu_pct_of_allocation":691.0,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"_aws":{"Timestamp":1796558400713,"CloudWatchMetrics":[{"Namespace":"VoC","Dimensions":[["function_name","service"]],"Metrics":[{"Name":"ColdStart","Unit":"Count"}]}]},"function_name":"<MagicMock name='mock.lambda_context.function_name' id='271260945123040'>","service":"test-voc-api","ColdStart":[1.0]}
{"level":"INFO","location":"lambda_handler:6097","message":"Returning response","timestamp":"2026-12-06 12:00:00,724+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='271260945123040'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='271260945123376'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='271260945123712'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='271260945124048'>","status_code":200,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-06 12:00:00,724+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='271260945123040'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='271260945123712'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='271260945124048'>","cpu_ms":10.4,"wall_ms":10.5,"cpu_pct_of_allocation":690.9,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"api_delete_prioritization_row:4144","message":"Deleted prioritization row row_ec1559dc32981a2e8ac45dc8ab2a9ddb (default: False) with 0 ballot(s)","timestamp":"2026-12-06 12:00:00,742+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='271260945123040'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='271260945123376'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='271260945123712'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='271260945124048'>","workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"lambda_handler:6097","message":"Returning response","timestamp":"2026-12-06 12:00:00,743+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='271260945123040'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='271260945123376'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='271260945123712'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='271260945124048'>","status_code":200,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-06 12:00:00,743+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='271260945123040'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='271260945123712'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='271260945124048'>","cpu_ms":15.5,"wall_ms":15.5,"cpu_pct_of_allocation":690.9,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
------------------------------ Captured log call -------------------------------
INFO     test-voc-api:projects_handler.py:6097 Returning response
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
INFO     test-voc-api:projects_handler.py:6097 Returning response
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
INFO     test-voc-api:projects_handler.py:4144 Deleted prioritization row row_ec1559dc32981a2e8ac45dc8ab2a9ddb (default: False) with 0 ballot(s)
INFO     test-voc-api:projects_handler.py:6097 Returning response
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_board_routes_workspace.py::test_a_workspace_rows_delete_closes_its_own_room_vote
============================== 1 failed in 0.85s ===============================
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

voc-datalake/lambda/api/test/test_board_routes_workspace.py .            [100%]

============================== 1 passed in 0.82s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_board_routes_workspace.py .            [100%]

============================== 1 passed in 0.84s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_board_routes_workspace.py .            [100%]

============================== 1 passed in 1.02s ===============================
```

## Reasons

- **tests_item**: deleting A's row closes A's open vote of it and removes its pointer, and the deployment's vote of the same id stays open.
- **real_path**: the projects API's own row delete runs through its Powertools app and middleware over moto's tables, with the real close (`shared/voting_session_close.close_row_sessions`); the seam's `RESOLVE` is set on by the test.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected statuses, keys, boards and counts are the test's literals (each board's row names
  its scope) or rows read back from the tables, not values the handler computed.
- **stable_3x**: three green runs, each alone. No sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/api/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree 3ae5d0e2 at bd21202f1 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/228 on voc-lead's carry of the five (7.306.00 to 7.310.00) and its landing fixes (tree 447d95b6, at 1af767042): its file or one it imports changed (S12a-2a's 409 for a request naming no workspace, and the landing's suite fixes), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/231 on voc-lead's train (7.320.00 to 7.337.01 and its landing fixes, at 3a35cad73): a file it reads changed on the train, which moved its digest. The Break, Red and Green above are this run's, the break the earlier verdict's own, applied to the file as it is now.
- **Re-recorded** by voc-eval3/1: Re-recorded at train 7's frozen f7af9095d (voc-mp-g's S7 series, 7.351.00 to 7.359.00, and its landing fixes moved this test's digest): the verdict's own break replayed on today's code, red at its assertion, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Red and Green above are this run's.
