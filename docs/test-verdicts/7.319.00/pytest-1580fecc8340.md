---
item: 7.319.00
test: voc-datalake/lambda/api/test/test_email_inbox_workspace.py::test_a_failed_caps_save_keeps_the_claim_of_an_address_already_on
digest: 167cbf76f683327660686989fc3dffc0ba85bf3323e144dbd61e9b1ef178deba
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-b/author
sha: 07e3d7e4e7f261809d503767955457a370dd4239
tree: ef03e12803a51cfe802353fe7f9d32888735fc65
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The email inbox's settings per workspace (E1), behind the projects seam.
- Its three routes (`INBOX_ROUTES`: `GET`/`PUT /settings/email-inbox`, `POST .../feedback-type-dimension`) take their
  scope from the projects seam and act in the request's workspace for its own admins, the role read fresh: the
  workspace's own caps and counters, its own PII policy and dimensions, and the defaults when it has no row.
- One address per workspace, `{slug}@<domain>`: `address_enabled: true` claims `EMAIL_INBOX#{slug}` / `META` in
  voc-aggregates (`claim_inbox`, a conditional put of a new key naming the workspace and nothing else); the settings
  API writes nothing in voc-workspaces. A 409 refuses an address that is taken, reserved (the deployment's aliases and
  the system local parts) or not deployed, before anything is written. The claim is released when the row cannot be
  written, only if that save wrote it (an address already on keeps its claim); every save that leaves the address off
  releases any claim of the workspace's, and only its own (`release_inbox`, conditional on the claim naming it).
- The address is on only while the row says on and the claim names the workspace (`_address_on`, through
  `claimed_by`): the settings read it so, and a save that leaves `address_enabled` out keeps it as the page
  shows it (a row saying on without its claim stays off and is never claimed again).
- The workspace hard delete sweeps the inbox's caps and counters with its settings; the claim stays, as the slug
  guard does, and the completed delete's record says so (`KEPT`'s `inbox_claim`).
- With the seam off (`RESOLVE` off, as in production until the flip) the three routes are the deployment's, as
  before.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_email_inbox_workspace.py::test_a_failed_caps_save_keeps_the_claim_of_an_address_already_on
```

Every run below is this command, run from the root of a scratch tree checked out at 7659a4429 (the author's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

A failed save releases the claim even when it did not write it.

```diff
diff --git a/voc-datalake/lambda/api/settings_handler.py b/voc-datalake/lambda/api/settings_handler.py
--- a/voc-datalake/lambda/api/settings_handler.py
+++ b/voc-datalake/lambda/api/settings_handler.py
@@ -2652,7 +2652,7 @@
         _configured_table().put_item(Item=item)
     except Exception:
         # (only a claim this save wrote: an address already on keeps its claim when a caps save fails)
-        if created:
+        if True:
             release_inbox(_configured_table(), slug, workspace)
         raise
 
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_______ test_a_failed_caps_save_keeps_the_claim_of_an_address_already_on _______
voc-datalake/lambda/api/test/test_email_inbox_workspace.py:179: in test_a_failed_caps_save_keeps_the_claim_of_an_address_already_on
    assert (_claim('acme') or {}).get('workspace_id') == WS_A
E   AssertionError: assert None == 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
E    +  where None = <built-in method get of dict object at 0xf1d7e5ffdb00>('workspace_id')
E    +    where <built-in method get of dict object at 0xf1d7e5ffdb00> = (None or {}).get
E    +      where None = _claim('acme')
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"put_email_inbox_route:2625","message":"Email inbox caps saved","timestamp":"2026-12-09 12:00:00,852+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='265909673031872'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='265909673032208'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='265909673032544'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='265909673032880'>","daily_cap":50,"sender_daily_cap":5,"daily_model_calls":100,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-09 12:00:00,859+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='265909673031872'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='265909673032544'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='265909673032880'>","cpu_ms":15.6,"wall_ms":15.6,"cpu_pct_of_allocation":691.0,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"_aws":{"Timestamp":1796817600859,"CloudWatchMetrics":[{"Namespace":"VoC","Dimensions":[["function_name","service"]],"Metrics":[{"Name":"ColdStart","Unit":"Count"}]}]},"function_name":"<MagicMock name='mock.lambda_context.function_name' id='265909673031872'>","service":"test-voc-api","ColdStart":[1.0]}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-09 12:00:00,872+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='265909673031872'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='265909673032544'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='265909673032880'>","cpu_ms":12.7,"wall_ms":12.7,"cpu_pct_of_allocation":691.0,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
------------------------------ Captured log call -------------------------------
INFO     test-voc-api:settings_handler.py:2625 Email inbox caps saved
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
ERROR    aws_lambda_powertools.tracing.tracer:tracer.py:720 Exception received from 'settings_handler.put_email_inbox_route' method
Traceback (most recent call last):
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/tracing/tracer.py", line 712, in decorate
    response = method(*args, **kwargs)
  File "<scratch>/voc-datalake/lambda/api/settings_handler.py", line 2624, in put_email_inbox_route
    _save_workspace_inbox(scope, body, caps, by)
    ~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^
  File "<scratch>/voc-datalake/lambda/api/settings_handler.py", line 2648, in _save_workspace_inbox
    _configured_table().put_item(Item=item)
    ~~~~~~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^
  File "<scratch>/voc-datalake/lambda/api/test/test_email_inbox_workspace.py", line 162, in put_item
    raise RuntimeError('throttled')
RuntimeError: throttled
ERROR    aws_lambda_powertools.event_handler.api_gateway:api_gateway.py:3030 throttled
Traceback (most recent call last):
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py", line 3019, in _call_route
    route(router_middlewares=self._router_middlewares, app=self, route_arguments=route_arguments),
    ~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py", line 543, in __call__
    return self._middleware_stack(app)
           ~~~~~~~~~~~~~~~~~~~~~~^^^^^
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py", line 1509, in __call__
    return self.current_middleware(app, self.next_middleware, **extra_kwargs)
           ~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/middlewares/base.py", line 121, in __call__
    return self.handler(app, next_middleware)
           ~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/middlewares/openapi_validation.py", line 138, in handler
    return next_middleware(app)
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py", line 1509, in __call__
    return self.current_middleware(app, self.next_middleware, **extra_kwargs)
           ~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<scratch>/voc-datalake/lambda/shared/api.py", line 373, in _app_clients_only
    return next_middleware(app)
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py", line 1509, in __call__
    return self.current_middleware(app, self.next_middleware, **extra_kwargs)
           ~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<scratch>/voc-datalake/lambda/shared/api.py", line 382, in _redact_response_overrides
    response = next_middleware(app)
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py", line 1509, in __call__
    return self.current_middleware(app, self.next_middleware, **extra_kwargs)
           ~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/middlewares/base.py", line 121, in __call__
    return self.handler(app, next_middleware)
           ~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/middlewares/openapi_validation.py", line 299, in handler
    response = next_middleware(app)
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py", line 1509, in __call__
    return self.current_middleware(app, self.next_middleware, **extra_kwargs)
           ~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py", line 1639, in _registered_api_adapter
    return app._to_response(next_middleware(**route_args))
                            ~~~~~~~~~~~~~~~^^^^^^^^^^^^^^
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/tracing/tracer.py", line 712, in decorate
    response = method(*args, **kwargs)
  File "<scratch>/voc-datalake/lambda/api/settings_handler.py", line 2624, in put_email_inbox_route
    _save_workspace_inbox(scope, body, caps, by)
    ~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^
  File "<scratch>/voc-datalake/lambda/api/settings_handler.py", line 2648, in _save_workspace_inbox
    _configured_table().put_item(Item=item)
    ~~~~~~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^
  File "<scratch>/voc-datalake/lambda/api/test/test_email_inbox_workspace.py", line 162, in put_item
    raise RuntimeError('throttled')
RuntimeError: throttled
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
ERROR    aws_lambda_powertools.tracing.tracer:tracer.py:360 Exception received from lambda_handler
Traceback (most recent call last):
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/tracing/tracer.py", line 351, in decorate
    response = lambda_handler(event, context, **kwargs)
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/metrics/provider/base.py", line 208, in decorate
    response = lambda_handler(event, context, *args, **kwargs)
  File "<scratch>/voc-datalake/lambda/shared/invocation_cost.py", line 89, in wrapper
    return func(event, context)
  File "<scratch>/voc-datalake/lambda/shared/model_profile.py", line 142, in wrapper
    return func(event, context)
  File "<scratch>/voc-datalake/lambda/api/settings_handler.py", line 2948, in lambda_handler
    return app.resolve(event, context)
           ~~~~~~~~~~~^^^^^^^^^^^^^^^^
  File "<scratch>/voc-datalake/lambda/shared/api.py", line 343, in resolve
    response = super().resolve(event, context)
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py", line 2667, in resolve
    response = self._build_response(self._resolve())
                                    ~~~~~~~~~~~~~^^
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py", line 2909, in _resolve
    return self._call_route(route, route_keys)  # pass fn args
           ~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py", line 3019, in _call_route
    route(router_middlewares=self._router_middlewares, app=self, route_arguments=route_arguments),
    ~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py", line 543, in __call__
    return self._middleware_stack(app)
           ~~~~~~~~~~~~~~~~~~~~~~^^^^^
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py", line 1509, in __call__
    return self.current_middleware(app, self.next_middleware, **extra_kwargs)
           ~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/middlewares/base.py", line 121, in __call__
    return self.handler(app, next_middleware)
           ~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/middlewares/openapi_validation.py", line 138, in handler
    return next_middleware(app)
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py", line 1509, in __call__
    return self.current_middleware(app, self.next_middleware, **extra_kwargs)
           ~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<scratch>/voc-datalake/lambda/shared/api.py", line 373, in _app_clients_only
    return next_middleware(app)
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py", line 1509, in __call__
    return self.current_middleware(app, self.next_middleware, **extra_kwargs)
           ~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<scratch>/voc-datalake/lambda/shared/api.py", line 382, in _redact_response_overrides
    response = next_middleware(app)
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py", line 1509, in __call__
    return self.current_middleware(app, self.next_middleware, **extra_kwargs)
           ~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/middlewares/base.py", line 121, in __call__
    return self.handler(app, next_middleware)
           ~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/middlewares/openapi_validation.py", line 299, in handler
    response = next_middleware(app)
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py", line 1509, in __call__
    return self.current_middleware(app, self.next_middleware, **extra_kwargs)
           ~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py", line 1639, in _registered_api_adapter
    return app._to_response(next_middleware(**route_args))
                            ~~~~~~~~~~~~~~~^^^^^^^^^^^^^^
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/tracing/tracer.py", line 712, in decorate
    response = method(*args, **kwargs)
  File "<scratch>/voc-datalake/lambda/api/settings_handler.py", line 2624, in put_email_inbox_route
    _save_workspace_inbox(scope, body, caps, by)
    ~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^
  File "<scratch>/voc-datalake/lambda/api/settings_handler.py", line 2648, in _save_workspace_inbox
    _configured_table().put_item(Item=item)
    ~~~~~~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^
  File "<scratch>/voc-datalake/lambda/api/test/test_email_inbox_workspace.py", line 162, in put_item
    raise RuntimeError('throttled')
RuntimeError: throttled
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_email_inbox_workspace.py::test_a_failed_caps_save_keeps_the_claim_of_an_address_already_on
============================== 1 failed in 0.99s ===============================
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

voc-datalake/lambda/api/test/test_email_inbox_workspace.py .             [100%]

============================== 1 passed in 0.84s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_email_inbox_workspace.py .             [100%]

============================== 1 passed in 0.74s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_email_inbox_workspace.py .             [100%]

============================== 1 passed in 0.72s ===============================
```

## Reasons

- **tests_item**: with A's address already on, a caps save whose row write fails raises and leaves A's claim in place.
- **real_path**: the settings Lambda's own routes through its Powertools app (the cross-workspace settings world: workspaces A and B in moto, the aggregates and workspaces tables), with the handler's own scope, gate, claim and release (`shared/workspace_routing.py`). The seam's `RESOLVE` is set on by the test, as the flip will set it.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected statuses, codes, keys, claims and caps are the test's literals or rows read back
  from moto, not values the code computed.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/api/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree f9877e61 at c92ac348a (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/242 on voc-lead's train 13 (at 93eddc019) as 7.319.00, for its own evaluator, whose session was not running: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 28 (at f8fa1920e) as 7.319.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval3/1: train 32's frozen sha (07e3d7e4e) with voc-lead's landing fixes staged (tree ef03e128), taken for voc-eval (the Mac's 04:22): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
