---
item: 7.497.00
test: voc-datalake/lambda/api/test/test_workspaces_delete_belt.py::test_a_delete_of_a_workspace_whose_listing_row_is_not_active_is_refused_and_writes_nothing
digest: 75dec93fa281f8b5ed5c73669ffe5d5a7eba47fa61db2a2d34dd7cc7a75ac842
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-e/m3
sha: 16f6402a9e84b40c4a311845fcc7de734bc03089
tree: dad8343324350f6ad87a1f957a6a2baf4dd2b221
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_workspaces_delete_belt.py::test_a_delete_of_a_workspace_whose_listing_row_is_not_active_is_refused_and_writes_nothing
```

## Break

In `voc-datalake/lambda/shared/workspace_deletes.py`, `raise ConflictError(LISTING_NOT_ACTIVE) from error   # META active, the listing row migrating (7.497.00)` became `pass  # voc-eval3 break; META active, the listing row migrating (7.497.00)`. In my scratch tree at train 34's frozen sha (740b2ee67, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/workspace_deletes.py b/voc-datalake/lambda/shared/workspace_deletes.py
--- a/voc-datalake/lambda/shared/workspace_deletes.py
+++ b/voc-datalake/lambda/shared/workspace_deletes.py
@@ -455,7 +455,7 @@
     if isinstance(error, ClientError) and error.response.get('Error', {}).get('Code') == 'TransactionCanceledException':
         if (cancelled_by_condition(error, 1) and not cancelled_by_condition(error, 0)
                 and _listing_migrating(workspaces, row, ws)):
-            raise ConflictError(LISTING_NOT_ACTIVE) from error   # META active, the listing row migrating (7.497.00)
+            pass  # voc-eval3 break; META active, the listing row migrating (7.497.00)
         raise ConflictError(CHANGED_MEANWHILE) from error
     raise error
 
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_ test_a_delete_of_a_workspace_whose_listing_row_is_not_active_is_refused_and_writes_nothing _
voc-datalake/lambda/api/test/test_workspaces_delete_belt.py:54: in test_a_delete_of_a_workspace_whose_listing_row_is_not_active_is_refused_and_writes_nothing
    assert (status, body['error']) == (409, LISTING_NOT_ACTIVE)   # named: no "reload and try again"
    ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   assert (409, 'The wo...nd try again') == (409, 'This w...it to writes')
E     
E     At index 1 diff: 'The workspace changed while the delete was being requested. Reload and try again' != "This workspace is still being set up by the deployment's move into workspaces: it can be deleted once that move opens it to writes"
E     Use -v to get more diff
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"answer:444","message":"Conflict error: The workspace changed while the delete was being requested. Reload and try again","timestamp":"2026-12-09 12:00:01,572+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='278665828233104'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='278665852392448'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='278665828235792'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='278665828230416'>","workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-09 12:00:01,575+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='278665828233104'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='278665828235792'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='278665828230416'>","cpu_ms":27.5,"wall_ms":1027.5,"cpu_pct_of_allocation":18.5,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"_aws":{"Timestamp":1796817601575,"CloudWatchMetrics":[{"Namespace":"VoC","Dimensions":[["function_name","service"]],"Metrics":[{"Name":"ColdStart","Unit":"Count"}]}]},"function_name":"<MagicMock name='mock.lambda_context.function_name' id='278665828233104'>","service":"test-voc-api","ColdStart":[1.0]}
------------------------------ Captured log call -------------------------------
INFO     test-voc-api:api.py:444 Conflict error: The workspace changed while the delete was being requested. Reload and try again
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_workspaces_delete_belt.py::test_a_delete_of_a_workspace_whose_listing_row_is_not_active_is_refused_and_writes_nothing
============================== 1 failed in 1.72s ===============================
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

============================== 1 passed in 1.69s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_workspaces_delete_belt.py .            [100%]

============================== 1 passed in 1.69s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_workspaces_delete_belt.py .            [100%]

============================== 1 passed in 1.68s ===============================
```

## Reasons

`test_a_delete_of_a_workspace_whose_listing_row_is_not_active_is_refused_and_writes_nothing`: as its name says. Real path: the workspace delete's routes through the API's handler (shared/workspace_deletes.py) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Its breaks written here, at the frozen sha.
- **Re-recorded** by voc-eval3/1: train 36's frozen sha (ec9a1890a, nothing staged): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 37's landing commit (16f6402a9): 7.514.00's lib/test-support/iam-statements.ts change and the landing fix (shared/workspace_deletes.py) moved the digest; the test and its Break unchanged. The Break above is the recorded one, replayed; the Red and Green above are this run's.
