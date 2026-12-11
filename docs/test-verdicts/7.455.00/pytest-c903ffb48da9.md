---
item: 7.455.00
test: voc-datalake/lambda/api/test/test_feature_boards_workspace_routes.py::test_a_board_deleted_with_its_requests_in_a_workspace_leaves_every_other_place_whole
digest: 43033bdcb2810f3cc2fa9c6b410ef65cb47dc716ae5e7f59d27f87296fd9eb09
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

3h, the feedback boards' workspace form, B2a (voc-mp-g's design, voc-lead.md 21:15 and 00:09): the boards' and requests' routes act in the request's workspace, the engagement API's first routes to.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_feature_boards_workspace_routes.py::test_a_board_deleted_with_its_requests_in_a_workspace_leaves_every_other_place_whole
```

## Break

In `voc-datalake/lambda/shared/feature_boards_delete.py`, `delete_request(table, request, workspace=workspace)` became `delete_request(table, request)  # voc-eval break`. In my scratch tree at train 28's frozen sha (f8fa1920e, voc-mp-work's HEAD with voc-lead's four landing fixes staged, tree b769940a); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/feature_boards_delete.py b/voc-datalake/lambda/shared/feature_boards_delete.py
index 66e18487d..b862b1a71 100644
--- a/voc-datalake/lambda/shared/feature_boards_delete.py
+++ b/voc-datalake/lambda/shared/feature_boards_delete.py
@@ -133,7 +133,7 @@ def _delete_one(table: Any, request_id: str, archive: _Archiver, actor: Mapping[
     if request is None:
         return 0
     archive()
-    delete_request(table, request, workspace=workspace)
+    delete_request(table, request)  # voc-eval break
     record_feature_request_delete(table, request, actor, reason='board deleted', workspace=workspace)
     return 1
 
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_ test_a_board_deleted_with_its_requests_in_a_workspace_leaves_every_other_place_whole _
voc-datalake/lambda/api/test/test_feature_boards_workspace_routes.py:198: in test_a_board_deleted_with_its_requests_in_a_workspace_leaves_every_other_place_whole
    assert done
E   assert False
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"remove_board:126","message":"Board emptying","timestamp":"2026-12-11 12:00:00,642+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='272057740552784'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='272057740553120'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='272057740553456'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='272057740553792'>","board_id":"brd_0000000a","requests_deleted":1,"remaining":1,"by":"sub-ada","workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-11 12:00:00,643+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='272057740552784'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='272057740553456'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='272057740553792'>","cpu_ms":91.9,"wall_ms":91.9,"cpu_pct_of_allocation":691.0,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"_aws":{"Timestamp":1796990400643,"CloudWatchMetrics":[{"Namespace":"VoC","Dimensions":[["function_name","service"]],"Metrics":[{"Name":"ColdStart","Unit":"Count"}]}]},"function_name":"<MagicMock name='mock.lambda_context.function_name' id='272057740552784'>","service":"test-voc-api","ColdStart":[1.0]}
{"level":"INFO","location":"remove_board:126","message":"Board emptying","timestamp":"2026-12-11 12:00:00,658+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='272057740552784'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='272057740553120'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='272057740553456'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='272057740553792'>","board_id":"brd_0000000a","requests_deleted":1,"remaining":1,"by":"sub-ada","workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-11 12:00:00,659+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='272057740552784'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='272057740553456'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='272057740553792'>","cpu_ms":15.7,"wall_ms":15.7,"cpu_pct_of_allocation":690.9,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"remove_board:126","message":"Board emptying","timestamp":"2026-12-11 12:00:00,674+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='272057740552784'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='272057740553120'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='272057740553456'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='272057740553792'>","board_id":"brd_0000000a","requests_deleted":1,"remaining":1,"by":"sub-ada","workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-11 12:00:00,674+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='272057740552784'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='272057740553456'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='272057740553792'>","cpu_ms":15.0,"wall_ms":15.0,"cpu_pct_of_allocation":691.0,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"remove_board:126","message":"Board emptying","timestamp":"2026-12-11 12:00:00,688+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='272057740552784'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='272057740553120'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='272057740553456'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='272057740553792'>","board_id":"brd_0000000a","requests_deleted":1,"remaining":1,"by":"sub-ada","workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-11 12:00:00,688+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='272057740552784'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='272057740553456'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='272057740553792'>","cpu_ms":14.2,"wall_ms":14.2,"cpu_pct_of_allocation":691.0,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"remove_board:126","message":"Board emptying","timestamp":"2026-12-11 12:00:00,703+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='272057740552784'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='272057740553120'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='272057740553456'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='272057740553792'>","board_id":"brd_0000000a","requests_deleted":1,"remaining":1,"by":"sub-ada","workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-11 12:00:00,703+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='272057740552784'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='272057740553456'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='272057740553792'>","cpu_ms":14.3,"wall_ms":14.3,"cpu_pct_of_allocation":690.9,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
------------------------------ Captured log call -------------------------------
INFO     test-voc-api:feature_boards_routes.py:126 Board emptying
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
INFO     test-voc-api:feature_boards_routes.py:126 Board emptying
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
INFO     test-voc-api:feature_boards_routes.py:126 Board emptying
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
INFO     test-voc-api:feature_boards_routes.py:126 Board emptying
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
INFO     test-voc-api:feature_boards_routes.py:126 Board emptying
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_feature_boards_workspace_routes.py::test_a_board_deleted_with_its_requests_in_a_workspace_leaves_every_other_place_whole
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

voc-datalake/lambda/api/test/test_feature_boards_workspace_routes.py .   [100%]

============================== 1 passed in 0.74s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_feature_boards_workspace_routes.py .   [100%]

============================== 1 passed in 0.74s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_feature_boards_workspace_routes.py .   [100%]

============================== 1 passed in 0.75s ===============================
```

## Reasons

`test_a_board_deleted_with_its_requests_in_a_workspace_leaves_every_other_place_whole`: as its name says. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 07:0x and 10:2x (12-08) lines and voc-eval's B2a in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: train 32's frozen sha (07e3d7e4e, nothing staged): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 32's frozen sha (07e3d7e4e) with voc-lead's landing fixes staged (tree 5f4804ab): the entry moved with the staged test helper (cross_workspace_worlds.py, 04:44) its test loads The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 33's frozen sha (418943abe) with voc-lead's landing fix staged (tree 1dfa6384): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 37's landing commit (16f6402a9): 7.514.00's lib/test-support/iam-statements.ts change and the landing fix (shared/workspace_deletes.py) moved the digest; the test and its Break unchanged. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
