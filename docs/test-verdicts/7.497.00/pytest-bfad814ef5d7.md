---
item: 7.497.00
test: voc-datalake/lambda/api/test/test_workspaces_delete_belt.py::test_a_cancel_of_a_delete_that_began_is_too_late_whatever_its_listing_row_reads
digest: fb8c7c5f2767657659acc9addd1aa4e08ebc4b0e234cf4d6c4e73d28b5a6bc30
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-e/m3
sha: ec9a1890a73410f660affbd716c5bc69e4248fd2
tree: cb4199ab3404c268806ffe626a5d501fda623411
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The workspace delete's belt beside M3-2's refusal (voc-mp-d agreed): a delete moves the listing row only from active, and its cancel back to active only from deleting, so a marked default's listing r…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_workspaces_delete_belt.py::test_a_cancel_of_a_delete_that_began_is_too_late_whatever_its_listing_row_reads
```

## Break

In `voc-datalake/lambda/shared/workspace_deletes.py`, `if (cancelled_by_condition(error, 2) and not cancelled_by_condition(error, 0); and not cancelled_by_condition(error, 1)):` became `if cancelled_by_condition(error, 2):  # voc-eval3 break`. In my scratch tree at train 34's frozen sha (740b2ee67, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/workspace_deletes.py b/voc-datalake/lambda/shared/workspace_deletes.py
--- a/voc-datalake/lambda/shared/workspace_deletes.py
+++ b/voc-datalake/lambda/shared/workspace_deletes.py
@@ -648,8 +648,7 @@
         if now_row.get('status') == CANCELLED:
             return job_view(now_row, now)
         # DynamoDB reports every entry whose condition failed, so the job row and META both passed here.
-        if (cancelled_by_condition(error, 2) and not cancelled_by_condition(error, 0)
-                and not cancelled_by_condition(error, 1)):
+        if cancelled_by_condition(error, 2):  # voc-eval3 break
             # only the listing row refused (7.497.00): the delete goes on, so say it where an operator looks (D5)
             logger.warning('Workspace delete cancel refused: its listing row is out of step; the delete still runs',
                            extra={'workspace_id': scope.ws, 'fence_at': str(now_row.get('fence_at'))})
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_ test_a_cancel_of_a_delete_that_began_is_too_late_whatever_its_listing_row_reads _
voc-datalake/lambda/api/test/test_workspaces_delete_belt.py:117: in test_a_cancel_of_a_delete_that_began_is_too_late_whatever_its_listing_row_reads
    assert (status, body['error']) == (409, TOO_LATE_TO_CANCEL)
E   assert (409, 'The de...cancel again') == (409, 'The de...be cancelled')
E     
E     At index 1 diff: "The delete was not cancelled: the workspace's listing row no longer reads deleting, and the delete still runs when its waiting period ends. Ask an operator to find why the row moved before then (one reading migrating is the deployment's move and must not be set back), then cancel again" != 'The delete has begun deleting: it can no longer be cancelled'
E     Use -v to get more diff
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"request_delete:389","message":"Workspace delete requested","timestamp":"2026-12-09 12:00:00,580+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='263390394917488'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='263390394917824'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='263390394918160'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='263390394918496'>","workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-09 12:00:00,581+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='263390394917488'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='263390394918160'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='263390394918496'>","cpu_ms":19.1,"wall_ms":19.1,"cpu_pct_of_allocation":691.0,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"_aws":{"Timestamp":1796817600582,"CloudWatchMetrics":[{"Namespace":"VoC","Dimensions":[["function_name","service"]],"Metrics":[{"Name":"ColdStart","Unit":"Count"}]}]},"function_name":"<MagicMock name='mock.lambda_context.function_name' id='263390394917488'>","service":"test-voc-api","ColdStart":[1.0]}
{"level":"WARNING","location":"cancel_delete:625","message":"Workspace delete cancel refused: its listing row is out of step; the delete still runs","timestamp":"2026-12-09 12:00:00,603+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='263390394917488'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='263390394917824'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='263390394918160'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='263390394918496'>","workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8","fence_at":"2026-12-09T12:21:00.568856+00:00"}
{"level":"INFO","location":"answer:442","message":"Conflict error: The delete was not cancelled: the workspace's listing row no longer reads deleting, and the delete still runs when its waiting period ends. Ask an operator to find why the row moved before then (one reading migrating is the deployment's move and must not be set back), then cancel again","timestamp":"2026-12-09 12:00:00,603+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='263390394917488'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='263390394917824'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='263390394918160'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='263390394918496'>","workspace_id":"UNATTRIBUTED"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-09 12:00:00,603+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='263390394917488'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='263390394918160'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='263390394918496'>","cpu_ms":15.0,"wall_ms":15.0,"cpu_pct_of_allocation":691.0,"workspace_id":"UNATTRIBUTED"}
------------------------------ Captured log call -------------------------------
INFO     test-voc-api:workspace_deletes.py:389 Workspace delete requested
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
WARNING  test-voc-api:workspace_deletes.py:625 Workspace delete cancel refused: its listing row is out of step; the delete still runs
INFO     test-voc-api:api.py:442 Conflict error: The delete was not cancelled: the workspace's listing row no longer reads deleting, and the delete still runs when its waiting period ends. Ask an operator to find why the row moved before then (one reading migrating is the deployment's move and must not be set back), then cancel again
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_workspaces_delete_belt.py::test_a_cancel_of_a_delete_that_began_is_too_late_whatever_its_listing_row_reads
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

voc-datalake/lambda/api/test/test_workspaces_delete_belt.py .            [100%]

============================== 1 passed in 0.71s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_workspaces_delete_belt.py .            [100%]

============================== 1 passed in 0.69s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_workspaces_delete_belt.py .            [100%]

============================== 1 passed in 0.67s ===============================
```

## Reasons

The job row refuses too (the job began): too late to cancel, never the listing row's message. Real path: the workspace delete's routes through the API's handler (shared/workspace_deletes.py) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Its breaks written here, at the frozen sha.
- **Re-recorded** by voc-eval3/1: train 36's frozen sha (ec9a1890a, nothing staged): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
