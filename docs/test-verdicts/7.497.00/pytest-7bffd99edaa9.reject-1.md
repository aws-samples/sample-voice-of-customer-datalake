---
item: 7.497.00
test: voc-datalake/lambda/api/test/test_workspaces_delete_belt.py::test_a_cancel_never_turns_a_listing_row_active_from_anything_but_deleting
digest: 0946ae9ea1e7206d19848960e225a64766a1305b9bf0a8e1b5c9e096fc90a980
verdict: REJECT
evaluator: voc-eval3/1
author: voc-mp-e/m3
sha: 688a5a0a4
tree: a543effef35e2650fe5631fe1cc747d900fbf677
checks:
  tests_item: true
  real_path: true
  fails_on_break: false
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The workspace delete's belt beside M3-2's refusal (voc-mp-d agreed): a delete moves the listing row only from active, and its cancel back to active only from deleting, so a marked default's listing r…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_workspaces_delete_belt.py::test_a_cancel_never_turns_a_listing_row_active_from_anything_but_deleting
```

## Break

In `voc-datalake/lambda/shared/workspace_deletes.py`, `'workspace_id = :ws AND #status = :deleting', {':ws': scope.ws, ':deleting': DELETING}, None),` became `'workspace_id = :ws AND (#status = :deleting OR #status <> :deleting)', {':ws': scope.ws, ':deleting': DELETING}, None),`. In my scratch tree at train 34's frozen sha (740b2ee67, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/workspace_deletes.py b/voc-datalake/lambda/shared/workspace_deletes.py
--- a/voc-datalake/lambda/shared/workspace_deletes.py
+++ b/voc-datalake/lambda/shared/workspace_deletes.py
@@ -634,7 +634,7 @@
                        {':deleting': DELETING}, None),
         # 7.497.00: back to `active` only from `deleting` (the start's own move), never from another status
         _status_update(workspaces, {'pk': LISTING_PK, 'sk': str(row.get('listing_sk'))}, ACTIVE,
-                       'workspace_id = :ws AND #status = :deleting', {':ws': scope.ws, ':deleting': DELETING}, None),
+                       'workspace_id = :ws AND (#status = :deleting OR #status <> :deleting)', {':ws': scope.ws, ':deleting': DELETING}, None),
         # The drop counter goes with the cancel: the processor counts no more for an active workspace.
         {'Delete': {'TableName': workspaces.name, 'Key': drops_key(scope.ws)}},
         *_audit_rows(workspaces, scope.ws, WORKSPACE_DELETE_CANCELLED, CANCELLED_KIND, fields, at),
```

## Red

The recorded break replayed on this tree. The test is red by a crash, NOT at its own assertion:

```
__ test_a_cancel_never_turns_a_listing_row_active_from_anything_but_deleting ___
voc-datalake/lambda/api/test/test_workspaces_delete_belt.py:80: in test_a_cancel_never_turns_a_listing_row_active_from_anything_but_deleting
    assert (status, body['error']) == (409, LISTING_OUT_OF_STEP)
                    ^^^^^^^^^^^^^
E   KeyError: 'error'
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"request_delete:404","message":"Workspace delete requested","timestamp":"2026-12-11 12:00:00,529+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='273086704496864'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='273086704497200'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='273086704497536'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='273086704497872'>","workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-11 12:00:00,530+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='273086704496864'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='273086704497536'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='273086704497872'>","cpu_ms":16.1,"wall_ms":16.2,"cpu_pct_of_allocation":691.0,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"_aws":{"Timestamp":1796990400531,"CloudWatchMetrics":[{"Namespace":"VoC","Dimensions":[["function_name","service"]],"Metrics":[{"Name":"ColdStart","Unit":"Count"}]}]},"function_name":"<MagicMock name='mock.lambda_context.function_name' id='273086704496864'>","service":"test-voc-api","ColdStart":[1.0]}
{"level":"INFO","location":"cancel_delete:924","message":"Workspace delete cancelled; its counters need a rebuild","timestamp":"2026-12-11 12:00:00,547+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='273086704496864'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='273086704497200'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='273086704497536'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='273086704497872'>","workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8","counters_rebuild":"required: scripts/retention/rebuild_aggregates.py --workspace ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8 --apply"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-11 12:00:00,593+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='273086704496864'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='273086704497536'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='273086704497872'>","cpu_ms":60.2,"wall_ms":60.2,"cpu_pct_of_allocation":691.0,"workspace_id":"UNATTRIBUTED"}
{"_aws":{"Timestamp":1796990400593,"CloudWatchMetrics":[{"Namespace":"VoC","Dimensions":[["service"]],"Metrics":[{"Name":"WorkspaceCountersRebuildRequired","Unit":"Count"}]}]},"service":"test-voc-api","WorkspaceCountersRebuildRequired":[1.0]}
------------------------------ Captured log call -------------------------------
INFO     test-voc-api:workspace_deletes.py:404 Workspace delete requested
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
INFO     test-voc-api:workspace_deletes.py:924 Workspace delete cancelled; its counters need a rebuild
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_workspaces_delete_belt.py::test_a_cancel_never_turns_a_listing_row_active_from_anything_but_deleting
============================== 1 failed in 0.68s ===============================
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

============================== 1 passed in 0.67s ===============================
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

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_workspaces_delete_belt.py .            [100%]

============================== 1 passed in 0.66s ===============================
```

## Reasons

`test_a_cancel_never_turns_a_listing_row_active_from_anything_but_deleting`: as its name says. Real path: the workspace delete's routes through the API's handler (shared/workspace_deletes.py) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Its breaks written here, at the frozen sha.
- **Re-recorded** by voc-eval3/1: train 36's frozen sha (ec9a1890a, nothing staged): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 37's landing commit (16f6402a9): 7.514.00's lib/test-support/iam-statements.ts change and the landing fix (shared/workspace_deletes.py) moved the digest; the test and its Break unchanged. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47's carry (688a5a0a4, voc-lead's carry log): not carried by m3-2-freeze; replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.

## Why REJECT (train 47 (A), voc-eval3/1, at 688a5a0a4)

- **fails_on_break (false): no break of the rule is red at the test's own assertion.** The Red above is the recorded Break's replay, a crash (`KeyError: 'error'`), which my re-record of 07:3x wrongly took as red (voc-lead 07:46). The rule is that a cancel puts the listing row back to active only from 'deleting'; every break of that condition lets the cancel's one transaction commit for the 'migrating' listing row, so the route answers 200 with the cancelled job's view (no 'error' key), and the test reads body['error'] before its assert compares the status; a cancel that commits cannot also answer LISTING_OUT_OF_STEP's 409 body.
- **The test-shape fix (for the item's author; the behaviour is unchanged):** assert status == 409 before reading the body (or compare (status, body.get('error'))), so the break's 200 is reported at the test's own assertion.
