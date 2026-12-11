---
item: 7.475.00
test: voc-datalake/lambda/api/test/test_default_whole_source_erasure_route.py::test_another_workspace_m2_named_is_refused_by_its_slug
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_default_whole_source_erasure_route.py::test_another_workspace_m2_named_is_refused_by_its_slug
```

## Break

In `voc-datalake/lambda/shared/erasure_scope.py`, `return context.slug == DEFAULT_WORKSPACE_SLUG and aggregates is not None and is_migrations_default(; aggregates, context.ws)` became `return aggregates is not None and is_migrations_default(aggregates, context.ws)  # voc-eval3 break`. In my scratch tree at train 30's frozen sha (5a86bab0d) with the landing fix staged (tree ad970e4a, the staged files copied in and checked equal to the index); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/erasure_scope.py b/voc-datalake/lambda/shared/erasure_scope.py
--- a/voc-datalake/lambda/shared/erasure_scope.py
+++ b/voc-datalake/lambda/shared/erasure_scope.py
@@ -120,8 +120,7 @@
     fails, named, before anything is read or deleted, and the route needs no read of voc-workspaces' migration rows."""
     if context is None:
         return True
-    return context.slug == DEFAULT_WORKSPACE_SLUG and aggregates is not None and is_migrations_default(
-        aggregates, context.ws)
+    return aggregates is not None and is_migrations_default(aggregates, context.ws)  # voc-eval3 break
 
 
 def refuse_field_in_workspace(field: object, context: WorkspaceContext | None, aggregates: Any = None) -> None:
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
____________ test_another_workspace_m2_named_is_refused_by_its_slug ____________
voc-datalake/lambda/api/test/test_default_whole_source_erasure_route.py:138: in test_another_workspace_m2_named_is_refused_by_its_slug
    assert (status, body['error']) == (400, erasure_scope.WHOLE_SOURCE_NOT_IN_WORKSPACES)
E   assert (400, 'Unknown source') == (400, 'An era...yment admin.')
E     
E     At index 1 diff: 'Unknown source' != "An erasure in a workspace is by author, source_id, csv_row_id or email: a whole-source erasure is the deployment's, or default's own inside default. Send it without X-Workspace-Id as a deployment admin."
E     Use -v to get more diff
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"answer:486","message":"Validation error: Unknown source","timestamp":"2026-12-11 12:00:00,701+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='255518499138464'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='255518499138800'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='255518499139136'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='255518499139472'>","workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-11 12:00:00,702+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='255518499138464'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='255518499139136'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='255518499139472'>","cpu_ms":12.1,"wall_ms":12.1,"cpu_pct_of_allocation":691.0,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9"}
{"_aws":{"Timestamp":1796990400702,"CloudWatchMetrics":[{"Namespace":"VoC","Dimensions":[["function_name","service"]],"Metrics":[{"Name":"ColdStart","Unit":"Count"}]}]},"function_name":"<MagicMock name='mock.lambda_context.function_name' id='255518499138464'>","service":"test-voc-api","ColdStart":[1.0]}
------------------------------ Captured log call -------------------------------
ERROR    aws_lambda_powertools.tracing.tracer:tracer.py:720 Exception received from 'settings_handler.start_erasure_route' method
Traceback (most recent call last):
    response = method(*args, **kwargs)
  File "<scratch>/voc-datalake/lambda/api/settings_handler.py", line 2963, in start_erasure_route
    request = _erasure_request(body, context)
  File "<scratch>/voc-datalake/lambda/api/settings_handler.py", line 2765, in _erasure_request
    field, value, source = _erasure_target(body, context)
                           ~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^
  File "<scratch>/voc-datalake/lambda/api/settings_handler.py", line 2785, in _erasure_target
    source_value, source_id = _whole_source_request(body, value.strip(), source, context)
                              ~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<scratch>/voc-datalake/lambda/api/settings_handler.py", line 2814, in _whole_source_request
    raise ValidationError('Unknown source')
shared.exceptions.ValidationError: Unknown source
INFO     test-voc-api:api.py:486 Validation error: Unknown source
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_default_whole_source_erasure_route.py::test_another_workspace_m2_named_is_refused_by_its_slug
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

============================== 1 passed in 0.69s ===============================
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

## Reasons

The create-default record naming acme, slug ``acme``: refused by the slug alone, nothing started. Real path: the settings API's erasure routes (api/settings_handler.py and shared/erasure_scope.py, the request's own workspace resolver) through the handler over moto's tables, the worker's async invoke a stand-in the test reads; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helper's patch over a91965544 (voc-eval3's 18:4x (12-08) line in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
