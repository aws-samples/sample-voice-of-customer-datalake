---
item: 7.475.00
test: voc-datalake/lambda/api/test/test_default_whole_source_erasure_route.py::test_the_cut_over_is_left_to_the_worker
digest: 42718b2ddcaf9ce14dd9af1b813b626206e2899c6d7e5ba8634d390a3181e827
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-k/author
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

Default's own whole-source erasure: a route past the move for erasing one of default's sources.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_default_whole_source_erasure_route.py::test_the_cut_over_is_left_to_the_worker
```

## Break

In `voc-datalake/lambda/api/settings_handler.py`, `(nothing)` became `if __import__('shared.migration_freeze', fromlist=['_']).deployment_frozen(get_workspaces_table()):  # voc-eval3 break; raise ConflictError('frozen')`. In my scratch tree at train 30's frozen sha (5a86bab0d) with the landing fix staged (tree ad970e4a, the staged files copied in and checked equal to the index); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/api/settings_handler.py b/voc-datalake/lambda/api/settings_handler.py
--- a/voc-datalake/lambda/api/settings_handler.py
+++ b/voc-datalake/lambda/api/settings_handler.py
@@ -2908,6 +2908,8 @@
     if not RETENTION_FUNCTION:
         raise ConfigurationError('Retention worker not configured')
     body = json_object_body(app)
+    if __import__('shared.migration_freeze', fromlist=['_']).deployment_frozen(get_workspaces_table()):  # voc-eval3 break
+        raise ConflictError('frozen')
     refuse_field_in_workspace(body.get('field'), context, _configured_table())
     request = _erasure_request(body, context)
     job = _new_erasure_job(request, event, context)
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
___________________ test_the_cut_over_is_left_to_the_worker ____________________
voc-datalake/lambda/api/test/test_default_whole_source_erasure_route.py:148: in test_the_cut_over_is_left_to_the_worker
    assert status == 202, body
E   AssertionError: {'success': False, 'error': 'frozen'}
E   assert 409 == 202
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"answer:486","message":"Conflict error: frozen","timestamp":"2026-12-11 12:00:00,655+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='266534969012112'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='266534969014800'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='266534961490176'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='266534961488496'>","workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-11 12:00:00,656+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='266534969012112'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='266534961490176'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='266534961488496'>","cpu_ms":7.7,"wall_ms":7.7,"cpu_pct_of_allocation":691.0,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"_aws":{"Timestamp":1796990400656,"CloudWatchMetrics":[{"Namespace":"VoC","Dimensions":[["function_name","service"]],"Metrics":[{"Name":"ColdStart","Unit":"Count"}]}]},"function_name":"<MagicMock name='mock.lambda_context.function_name' id='266534969012112'>","service":"test-voc-api","ColdStart":[1.0]}
------------------------------ Captured log call -------------------------------
ERROR    aws_lambda_powertools.tracing.tracer:tracer.py:720 Exception received from 'settings_handler.start_erasure_route' method
Traceback (most recent call last):
    response = method(*args, **kwargs)
  File "<scratch>/voc-datalake/lambda/api/settings_handler.py", line 2963, in start_erasure_route
    raise ConflictError('frozen')
shared.exceptions.ConflictError: frozen
INFO     test-voc-api:api.py:486 Conflict error: frozen
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_default_whole_source_erasure_route.py::test_the_cut_over_is_left_to_the_worker
============================== 1 failed in 0.75s ===============================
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

voc-datalake/lambda/api/test/test_default_whole_source_erasure_route.py . [100%]

============================== 1 passed in 0.71s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_default_whole_source_erasure_route.py . [100%]

============================== 1 passed in 0.70s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_default_whole_source_erasure_route.py . [100%]

============================== 1 passed in 0.71s ===============================
```

## Reasons

M3's freeze row stands: the route reads no migration row and starts the job; the worker fails it, named, before anything is read (jobs/retention/test/test_default_whole_source_erasure.py, inside the cut-over). Real path: the settings API's erasure routes (api/settings_handler.py and shared/erasure_scope.py, the request's own workspace resolver) through the handler over moto's tables, the worker's async invoke a stand-in the test reads; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helper's patch over a91965544 (voc-eval3's 18:4x (12-08) line in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
