---
item: 7.497.00
test: voc-datalake/lambda/api/test/test_workspaces_delete_belt.py::test_an_ordinary_delete_and_its_cancel_still_move_both_rows
digest: 614ade60df2a1d0b8bef2ad05bf7dd4bbe825ee44c8135dbf9989557ca5a3a45
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-e/m3
sha: 6e618332404fe6075bbf1cbcaf2d8f9117084e8f
tree: 789524e2c5e9696aa921bf2064c0fa79ab2568e9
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_workspaces_delete_belt.py::test_an_ordinary_delete_and_its_cancel_still_move_both_rows
```

## Break

(Refitted to the code as it is now, the same rule: M4 made the listing row's condition `#status = :before`; the break still inverts it, so the listing row moves only from another status than META's.) In `voc-datalake/lambda/shared/workspace_deletes.py`, `'workspace_id = :ws AND #status = :active', {':ws': ws, ':active': ACTIVE}, at),` became `'workspace_id = :ws AND #status <> :active', {':ws': ws, ':active': ACTIVE}, at),`. In my scratch tree at train 34's frozen sha (740b2ee67, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/workspace_deletes.py b/voc-datalake/lambda/shared/workspace_deletes.py
index 7443d595b..3fed82c83 100644
--- a/voc-datalake/lambda/shared/workspace_deletes.py
+++ b/voc-datalake/lambda/shared/workspace_deletes.py
@@ -454,7 +454,7 @@ def _request_items(workspaces: Any, row: Mapping[str, Any], before: str,
         # (7.476.00: META active, the listing migrating until M3-5) is never touched by the route's delete: the start
         # is refused (LISTING_NOT_ACTIVE)
         _status_update(workspaces, {'pk': LISTING_PK, 'sk': row['listing_sk']}, DELETING,
-                       'workspace_id = :ws AND #status = :before', {':ws': ws, ':before': before}, at),
+                       'workspace_id = :ws AND #status <> :before', {':ws': ws, ':before': before}, at),
         _put(workspaces, row, 'attribute_not_exists(pk) OR #status = :cancelled', {':cancelled': CANCELLED}),
         # The drop counter, at 0: the processor adds only to one that exists (count_dropped), so none is created for
         # a workspace with no delete, and none again after the delete swept it.
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_________ test_an_ordinary_delete_and_its_cancel_still_move_both_rows __________
voc-datalake/lambda/api/test/test_workspaces_delete_belt.py:123: in test_an_ordinary_delete_and_its_cancel_still_move_both_rows
    assert _call(world, lambda_context)[0] == 202
E   assert 409 == 202
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"answer:486","message":"Conflict error: The workspace changed while the delete was being requested. Reload and try again","timestamp":"2026-12-11 12:00:01,551+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='250877500961328'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='250877500961664'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='250877500962000'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='250877500962336'>","workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-11 12:00:01,552+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='250877500961328'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='250877500962000'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='250877500962336'>","cpu_ms":24.4,"wall_ms":1024.5,"cpu_pct_of_allocation":16.5,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"_aws":{"Timestamp":1796990401553,"CloudWatchMetrics":[{"Namespace":"VoC","Dimensions":[["function_name","service"]],"Metrics":[{"Name":"ColdStart","Unit":"Count"}]}]},"function_name":"<MagicMock name='mock.lambda_context.function_name' id='250877500961328'>","service":"test-voc-api","ColdStart":[1.0]}
------------------------------ Captured log call -------------------------------
INFO     test-voc-api:api.py:486 Conflict error: The workspace changed while the delete was being requested. Reload and try again
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_workspaces_delete_belt.py::test_an_ordinary_delete_and_its_cancel_still_move_both_rows
============================== 1 failed in 1.70s ===============================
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

============================== 1 passed in 0.66s ===============================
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

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_workspaces_delete_belt.py .            [100%]

============================== 1 passed in 0.68s ===============================
```

## Reasons

`test_an_ordinary_delete_and_its_cancel_still_move_both_rows`: as its name says. Real path: the workspace delete's routes through the API's handler (shared/workspace_deletes.py) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (5 red in the run). Green 3/3 after the restore; no clock or sleep. Its breaks written here, at the frozen sha.
- **Re-recorded** by voc-eval3/1: train 36's frozen sha (ec9a1890a, nothing staged): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 37's landing commit (16f6402a9): M4 (7.518.00) and the landing fix changed shared/workspace_deletes.py; the test unchanged, its Break refitted by hand to the same rule. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47's carry (688a5a0a4, voc-lead's carry log): not carried by m3-2-freeze; replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 48's freeze (6e6183324): its rewrites moved the entry's digest; replayed once at the sha, its own Break, red at its own assertion. The Break above is the recorded one, replayed; the Red and Green above are this run's.
