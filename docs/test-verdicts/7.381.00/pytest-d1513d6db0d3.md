---
item: 7.381.00
test: voc-datalake/lambda/api/test/test_engineering_settings_workspace.py::test_a_route_not_moved_yet_answers_409_inside_a_workspace_before_it_runs[POST /agents/engineering/runs]
digest: 4f7fafb9fc6e2548e7f7dc1f0731e50f91df86f64635fe75634b2994e8eb462c
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-l/author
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

The engineering agents per workspace, slice 3g3-c (c1) of the project plan: the hard cap and the setup guide become a workspace's own, behind the projects seam.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_engineering_settings_workspace.py::test_a_route_not_moved_yet_answers_409_inside_a_workspace_before_it_runs[POST /agents/engineering/runs]'
```

## Break

In `lambda/shared/engineering_workspace.py`, `` made `('POST', '/agents/engineering/runs'),`. In my scratch tree at train 13's frozen sha (93eddc019, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/engineering_workspace.py b/voc-datalake/lambda/shared/engineering_workspace.py
index 8c8281fe4..f1817d213 100644
--- a/voc-datalake/lambda/shared/engineering_workspace.py
+++ b/voc-datalake/lambda/shared/engineering_workspace.py
@@ -33,6 +33,7 @@ __all__ = ['engineering_scope', 'refuse_engineering_not_moved']
 MOVED: Final = frozenset({
     ('GET', '/agents/engineering/settings'), ('PUT', '/agents/engineering/settings'),
     ('GET', '/agents/engineering/setup'), ('PUT', '/agents/engineering/setup'),
+    ('POST', '/agents/engineering/runs'),
 })
 #: The engineering family's paths: every ``/agents/engineering/…`` route, the engineering flow templates and a flow's
 #: expansion (cross_workspace_pending.py names each route).
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_ test_a_route_not_moved_yet_answers_409_inside_a_workspace_before_it_runs[POST /agents/engineering/runs] _
voc-datalake/lambda/api/test/test_engineering_settings_workspace.py:163: in test_a_route_not_moved_yet_answers_409_inside_a_workspace_before_it_runs
    assert (status, answer.get('code')) == (409, NOT_MOVED_CODE)
E   AssertionError: assert (503, None) == (409, 'not_per_workspace_yet')
E     
E     At index 0 diff: 503 != 409
E     Use -v to get more diff
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-11 12:00:00,611+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='261511404349360'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='261511404350032'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='261511404350368'>","cpu_ms":6.1,"wall_ms":6.1,"cpu_pct_of_allocation":690.9,"workspace_id":"UNATTRIBUTED"}
{"_aws":{"Timestamp":1796990400611,"CloudWatchMetrics":[{"Namespace":"VoC","Dimensions":[["function_name","service"]],"Metrics":[{"Name":"ColdStart","Unit":"Count"}]}]},"function_name":"<MagicMock name='mock.lambda_context.function_name' id='261511404349360'>","service":"test-voc-api","ColdStart":[1.0]}
------------------------------ Captured log call -------------------------------
ERROR    aws_lambda_powertools.tracing.tracer:tracer.py:720 Exception received from 'agents_handler.start_engineering_run' method
Traceback (most recent call last):
    response = method(*args, **kwargs)
  File "<scratch>/voc-datalake/lambda/api/agents_handler.py", line 2865, in start_engineering_run
    raise ServiceUnavailableError('runs cannot be started from here: the deployment names no start function')
shared.exceptions.ServiceUnavailableError: runs cannot be started from here: the deployment names no start function
ERROR    test-voc-api:api.py:486 API error: runs cannot be started from here: the deployment names no start function
Traceback (most recent call last):
    route(router_middlewares=self._router_middlewares, app=self, route_arguments=route_arguments),
    ~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
    return self._middleware_stack(app)
           ~~~~~~~~~~~~~~~~~~~~~~^^^^^
    return self.current_middleware(app, self.next_middleware, **extra_kwargs)
           ~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
    return self.handler(app, next_middleware)
           ~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^
    return next_middleware(app)
    return self.current_middleware(app, self.next_middleware, **extra_kwargs)
           ~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<scratch>/voc-datalake/lambda/shared/api.py", line 376, in _app_clients_only
    return next_middleware(app)
    return self.current_middleware(app, self.next_middleware, **extra_kwargs)
           ~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<scratch>/voc-datalake/lambda/shared/api.py", line 411, in _refuse_deployment_writes_while_frozen
    return next_middleware(app)
    return self.current_middleware(app, self.next_middleware, **extra_kwargs)
           ~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<scratch>/voc-datalake/lambda/shared/api.py", line 423, in _redact_response_overrides
    response = next_middleware(app)
    return self.current_middleware(app, self.next_middleware, **extra_kwargs)
           ~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<scratch>/voc-datalake/lambda/shared/engineering_workspace.py", line 63, in refuse_engineering_not_moved
    return next_middleware(app)
    return self.current_middleware(app, self.next_middleware, **extra_kwargs)
           ~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
    return self.handler(app, next_middleware)
           ~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^
    response = next_middleware(app)
    return self.current_middleware(app, self.next_middleware, **extra_kwargs)
           ~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
    return app._to_response(next_middleware(**route_args))
                            ~~~~~~~~~~~~~~~^^^^^^^^^^^^^^
    response = method(*args, **kwargs)
  File "<scratch>/voc-datalake/lambda/api/agents_handler.py", line 2865, in start_engineering_run
    raise ServiceUnavailableError('runs cannot be started from here: the deployment names no start function')
shared.exceptions.ServiceUnavailableError: runs cannot be started from here: the deployment names no start function
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_engineering_settings_workspace.py::test_a_route_not_moved_yet_answers_409_inside_a_workspace_before_it_runs[POST /agents/engineering/runs]
============================== 1 failed in 0.77s ===============================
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

voc-datalake/lambda/api/test/test_engineering_settings_workspace.py .    [100%]

============================== 1 passed in 0.69s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_engineering_settings_workspace.py .    [100%]

============================== 1 passed in 0.67s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_engineering_settings_workspace.py .    [100%]

============================== 1 passed in 0.66s ===============================
```

## Reasons

A deployment admin starting an engineering run while naming workspace A must get 409 `not_per_workspace_yet` and nothing may be written: the run route has not moved, so acting would touch the deployment's engineering rows from inside a workspace. Real handler and middleware; the status and code are literals. Red on I4, which lets the route through. (Re-judged at train 13's frozen 93eddc019, after its two landing fixes: the same break, red again here.)
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
