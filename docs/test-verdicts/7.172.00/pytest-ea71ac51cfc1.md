---
item: 7.172.00
test: voc-datalake/lambda/api/test/test_board_routes_workspace.py::test_the_board_offers_a_rows_delete_exactly_to_whom_its_route_accepts[ws-admin-outside-admins]
digest: 0e8d60aa789035f523e95f097ede04be2170e496102d2b2c59627a9c40d8f7ce
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-c/author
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

A fix: the prioritization page offered the scoring setup's editor and a row's delete by the deployment's admins group, while both routes accept by `_require_board_admin` (the deployment's admin, or a workspace's admin in that workspace). The board's read now answers `board_admin` from that same gate (`is_board_admin`), and the page follows it.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_board_routes_workspace.py::test_the_board_offers_a_rows_delete_exactly_to_whom_its_route_accepts[ws-admin-outside-admins]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at cf863f02f, the carry's base.

## Break

The board's read answers no one as its admin (`board_admin` false whatever `_require_board_admin` would say).

```diff
diff --git a/voc-datalake/lambda/api/projects_handler.py b/voc-datalake/lambda/api/projects_handler.py
--- a/voc-datalake/lambda/api/projects_handler.py
+++ b/voc-datalake/lambda/api/projects_handler.py
@@ -4435,7 +4435,7 @@
         'axes': axes_mod.wire_axes(setup['axes']),
         'config_version': setup['config_version'],
         # Whether this caller administers the board (``is_board_admin``, the setup save's and the row delete's gate).
-        'board_admin': is_board_admin(),
+        'board_admin': False,
     }
 
 
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_ test_the_board_offers_a_rows_delete_exactly_to_whom_its_route_accepts[ws-admin-outside-admins] _
voc-datalake/lambda/api/test/test_board_routes_workspace.py:281: in test_the_board_offers_a_rows_delete_exactly_to_whom_its_route_accepts
    assert board['board_admin'] is can, name
E   AssertionError: the workspace admin, outside the admins group
E   assert False is True
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"lambda_handler:6104","message":"Returning response","timestamp":"2026-12-06 12:00:00,684+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='261374473554304'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='261374473554640'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='261374473554976'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='261374473555312'>","status_code":200,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-06 12:00:00,685+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='261374473554304'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='261374473554976'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='261374473555312'>","cpu_ms":12.6,"wall_ms":12.6,"cpu_pct_of_allocation":690.9,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"_aws":{"Timestamp":1796558400685,"CloudWatchMetrics":[{"Namespace":"VoC","Dimensions":[["function_name","service"]],"Metrics":[{"Name":"ColdStart","Unit":"Count"}]}]},"function_name":"<MagicMock name='mock.lambda_context.function_name' id='261374473554304'>","service":"test-voc-api","ColdStart":[1.0]}
{"level":"INFO","location":"lambda_handler:6104","message":"Returning response","timestamp":"2026-12-06 12:00:00,695+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='261374473554304'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='261374473554640'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='261374473554976'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='261374473555312'>","status_code":200,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-06 12:00:00,695+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='261374473554304'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='261374473554976'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='261374473555312'>","cpu_ms":9.5,"wall_ms":9.5,"cpu_pct_of_allocation":690.9,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"lambda_handler:6104","message":"Returning response","timestamp":"2026-12-06 12:00:00,699+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='261374473554304'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='261374473554640'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='261374473554976'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='261374473555312'>","status_code":200,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-06 12:00:00,699+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='261374473554304'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='261374473554976'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='261374473555312'>","cpu_ms":4.4,"wall_ms":4.4,"cpu_pct_of_allocation":690.9,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
------------------------------ Captured log call -------------------------------
INFO     test-voc-api:projects_handler.py:6104 Returning response
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
INFO     test-voc-api:projects_handler.py:6104 Returning response
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
INFO     test-voc-api:projects_handler.py:6104 Returning response
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_board_routes_workspace.py::test_the_board_offers_a_rows_delete_exactly_to_whom_its_route_accepts[ws-admin-outside-admins]
============================== 1 failed in 0.80s ===============================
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

============================== 1 passed in 1.08s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_board_routes_workspace.py .            [100%]

============================== 1 passed in 0.81s ===============================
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

- **Tests the item.** The board must offer a row's delete to a workspace admin outside the admins group, whose delete the route accepts.
- **Real path.** The projects API's board routes run end to end through the seam and the gate over moto tables, the store edge; `RESOLVE` is turned on by the fixture.
- **Not a tautology.** The roles and the expected answers are literals of the test's parameters; the board's answer and the route's status are read from the API.
- **Fails on the break.** With `board_admin` false, the board hides the delete from an admin whose delete would land (line 258).
- **Stable.** Green 3/3 after the restore (and its file, 53 passed, before the break); no clock or sleep.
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
