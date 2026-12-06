---
item: 7.123.00
test: voc-datalake/lambda/api/test/test_board_routes_workspace.py::test_a_workspaces_board_reads_its_own_rows_only
digest: 0e8d60aa789035f523e95f097ede04be2170e496102d2b2c59627a9c40d8f7ce
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-d/author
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

The prioritization board takes the request's workspace through 7.103.00's seam (3h-S3c part 3): with the seam on, a workspace's rows, ballots and scoring setup live on its own board partition (`WS#{ws}#PRIORITIZATION`), its rows are filtered by the workspace's own roles (only its admin sees every row, never the deployment's `admins` group), only its admin saves its scoring setup, a workspace row's delete never closes the deployment's room vote, and the room votes (still the deployment's) refuse a request naming a workspace before any route. With the seam off, as in every deployment until the flip, everything is the deployment's as before.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_board_routes_workspace.py::test_a_workspaces_board_reads_its_own_rows_only
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at cf863f02f, the carry's base.
of the change (tree e9efc134 on voc-mp-d's 0b0356f7e, `git show :PATH`), on Python 3.15.2. Recorded at 31cd8ce0d
(7.116.00, on origin and an ancestor of the author's HEAD), as voc-lead asked. The author's tree was not edited.

## Break

The board's listing query reads the deployment's partition again (the writes stay A's). Moving every read and write to the deployment's (`_board_pk`) leaves this case green, since the visibility filter then hides the other projects' rows from A's editor; the write side is caught by `test_a_members_row_lands_on_their_workspaces_board_only`.

```diff
diff --git a/voc-datalake/lambda/api/projects_handler.py b/voc-datalake/lambda/api/projects_handler.py
--- a/voc-datalake/lambda/api/projects_handler.py
+++ b/voc-datalake/lambda/api/projects_handler.py
@@ -2425,7 +2425,7 @@
         raise ConfigurationError('Aggregates table not configured')
     items: list[dict] = []
     query_kwargs: dict[str, Any] = {
-        'KeyConditionExpression': Key('pk').eq(_board_pk()),
+        'KeyConditionExpression': Key('pk').eq(PRIORITIZATION_PK),
     }
     for _ in range(MAX_PRIORITIZATION_PAGES):
         response = table.query(**query_kwargs)
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_______________ test_a_workspaces_board_reads_its_own_rows_only ________________
voc-datalake/lambda/api/test/test_board_routes_workspace.py:196: in test_a_workspaces_board_reads_its_own_rows_only
    assert set(answer['rows']) == {mine}
E   AssertionError: assert set() == {'row_proj_20...0000_default'}
E     
E     Extra items in the right set:
E     'row_proj_20261127090000_aaaa0000_default'
E     Use -v to get more diff
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"lambda_handler:6104","message":"Returning response","timestamp":"2026-12-06 12:00:00,691+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='253051775158320'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='253051775158656'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='253051775158992'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='253051775159328'>","status_code":200,"workspace_id":"UNATTRIBUTED"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-06 12:00:00,692+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='253051775158320'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='253051775158992'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='253051775159328'>","cpu_ms":8.7,"wall_ms":8.7,"cpu_pct_of_allocation":690.9,"workspace_id":"UNATTRIBUTED"}
{"_aws":{"Timestamp":1796558400692,"CloudWatchMetrics":[{"Namespace":"VoC","Dimensions":[["function_name","service"]],"Metrics":[{"Name":"ColdStart","Unit":"Count"}]}]},"function_name":"<MagicMock name='mock.lambda_context.function_name' id='253051775158320'>","service":"test-voc-api","ColdStart":[1.0]}
{"level":"INFO","location":"lambda_handler:6104","message":"Returning response","timestamp":"2026-12-06 12:00:00,700+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='253051775158320'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='253051775158656'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='253051775158992'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='253051775159328'>","status_code":200,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-06 12:00:00,700+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='253051775158320'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='253051775158992'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='253051775159328'>","cpu_ms":7.8,"wall_ms":7.8,"cpu_pct_of_allocation":690.2,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9"}
{"level":"INFO","location":"lambda_handler:6104","message":"Returning response","timestamp":"2026-12-06 12:00:00,708+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='253051775158320'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='253051775158656'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='253051775158992'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='253051775159328'>","status_code":200,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-06 12:00:00,709+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='253051775158320'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='253051775158992'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='253051775159328'>","cpu_ms":8.1,"wall_ms":8.1,"cpu_pct_of_allocation":690.9,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"lambda_handler:6104","message":"Returning response","timestamp":"2026-12-06 12:00:00,715+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='253051775158320'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='253051775158656'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='253051775158992'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='253051775159328'>","status_code":200,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-06 12:00:00,715+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='253051775158320'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='253051775158992'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='253051775159328'>","cpu_ms":6.7,"wall_ms":6.7,"cpu_pct_of_allocation":690.9,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
------------------------------ Captured log call -------------------------------
INFO     test-voc-api:projects_handler.py:6104 Returning response
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
INFO     test-voc-api:projects_handler.py:6104 Returning response
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
INFO     test-voc-api:projects_handler.py:6104 Returning response
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
INFO     test-voc-api:projects_handler.py:6104 Returning response
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_board_routes_workspace.py::test_a_workspaces_board_reads_its_own_rows_only
============================== 1 failed in 0.82s ===============================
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

============================== 1 passed in 0.78s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_board_routes_workspace.py .            [100%]

============================== 1 passed in 0.76s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_board_routes_workspace.py .            [100%]

============================== 1 passed in 0.75s ===============================
```

## Reasons

- **Tests the item.** The same project ids have rows on the deployment's board and B's; A's board listing must hold A's row only. Broken, A's own row is missing (line 179).
- **Real path.** The projects API (and the ballots API for the room votes) run end to end through the seam, the
  workspace resolver and the project gate over a moto table (the store edge), each scope with its own board rows; the
  seam's `RESOLVE` is turned on by the fixture (off in the seam-off cases), as the flip will.
- **Not a tautology.** Statuses, texts and keys are literals or rows read back from the table.
- **Stable.** Green 3/3 after the restore (and the whole file, 44 passed, before the breaks); moto, no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Re-recorded** by voc-eval/127 on voc-lead's carry of voc-mp-e's c81839e23 as 7.220.00 (tree 88ca6bd6, at 24f3a1e74): its file or one it imports changed (S8-4's suites and fixtures), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/145 on voc-lead's carry of voc-mp-e's 19987656c as 7.237.00 (tree 9f0816e9, at cf863f02f): S8-5b's workspace threading changed this test's file, which moved its digest; the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/220 on voc-lead's carry of voc-mp-e's 3h-S12a-1 as 7.294.00 (tree 8aeb3bca, at 2c21dbb4c): its file or one it imports changed (the projects' switch: the request scope and its fixtures), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/221 on voc-lead's carry of voc-mp-e's 3h-S12a-1 as 7.294.00 (tree 70fee7cb, at 2c21dbb4c): its file or one it imports changed (the projects' switch and its landing fix: the request scope, its refusal's sentence and fixtures), which moved its digest. The Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree 3ae5d0e2 at bd21202f1 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/228 on voc-lead's carry of the five (7.306.00 to 7.310.00) and its landing fixes (tree 447d95b6, at 1af767042): its file or one it imports changed (S12a-2a's 409 for a request naming no workspace, and the landing's suite fixes), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/231 on voc-lead's train (7.320.00 to 7.337.01 and its landing fixes, at 3a35cad73): a file it reads changed on the train, which moved its digest. The Break, Red and Green above are this run's, the break the earlier verdict's own, applied to the file as it is now.
- **Re-recorded** by voc-eval3/1: Re-recorded at train 7's frozen f7af9095d (voc-mp-g's S7 series, 7.351.00 to 7.359.00, and its landing fixes moved this test's digest): the verdict's own break replayed on today's code, red at its assertion, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 16's frozen sha (43aa2230c): the entry moved with the S7 stack's and the landing fixes' edits to its test file or the files it reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
