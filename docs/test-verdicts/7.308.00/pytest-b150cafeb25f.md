---
item: 7.308.00
test: voc-datalake/lambda/api/test/test_project_routes_workspace.py::test_with_the_switch_on_a_request_naming_no_workspace_is_refused_before_any_read[GET /projects]
digest: e07e923dcf73bf155c432a19355fc0433b78a8e0ebb0a4ab4981d19e3adc2851
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-e/author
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

3h-S12a-2a, a deployment born on workspaces, its server half: with the projects' switch on, a project request that names no workspace is refused (409 `workspace_required`) before anything is read; the switch is recorded per deployment prefix in cdk.context.json, and a `-c` that contradicts the record fails the synth, naming the key to edit (a turn-off warning that it strands the workspaces' projects).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_project_routes_workspace.py::test_with_the_switch_on_a_request_naming_no_workspace_is_refused_before_any_read[GET /projects]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `docs` were made equal to the carry's tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 1af767042, the carry's HEAD.

## Break

With the switch on, a request that names no workspace is served the deployment's rows (no 409).

```diff
diff --git a/voc-datalake/lambda/api/projects_handler.py b/voc-datalake/lambda/api/projects_handler.py
--- a/voc-datalake/lambda/api/projects_handler.py
+++ b/voc-datalake/lambda/api/projects_handler.py
@@ -545,7 +545,7 @@
     # A write resolves the membership from the table, never the warm cache; so does the picker (it answers addresses).
     fresh = (method not in ('GET', 'HEAD') and key not in _POSTED_READS) or key in _FRESH_READS
     scope = project_request_scope.project_scope(raw_event, fresh=fresh)
-    if scope.workspace is None and project_request_scope.RESOLVE:
+    if False:
         raise ConflictError(project_request_scope.WORKSPACE_REQUIRED,
                             code=project_request_scope.WORKSPACE_REQUIRED_CODE)
     if scope.workspace is not None and key not in THREADED_ROUTES:
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_ test_with_the_switch_on_a_request_naming_no_workspace_is_refused_before_any_read[GET /projects] _
voc-datalake/lambda/api/test/test_project_routes_workspace.py:240: in test_with_the_switch_on_a_request_naming_no_workspace_is_refused_before_any_read
    assert (status, answer.get('code')) == (409, 'workspace_required')
E   AssertionError: assert (500, None) == (409, 'workspace_required')
E     
E     At index 0 diff: 500 != 409
E     Use -v to get more diff
----------------------------- Captured stdout call -----------------------------
{"level":"ERROR","location":"lambda_handler:6107","message":"Lambda handler error: a projects-table read","timestamp":"2026-12-06 12:00:00,649+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='263443752136928'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='263443752137264'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='263443752137600'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='263443752137936'>","workspace_id":"DEPLOYMENT","exception":"Traceback (most recent call last):\n  File \"<scratch>/voc-datalake/lambda/api/projects_handler.py\", line 6102, in lambda_handler\n    result = app.resolve(event, context)\n  File \"<scratch>/voc-datalake/lambda/shared/api.py\", line 343, in resolve\n    response = super().resolve(event, context)\n  File \"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py\", line 2652, in resolve\n    response = self._build_response(self._resolve())\n                                    ~~~~~~~~~~~~~^^\n  File \"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py\", line 2894, in _resolve\n    return self._call_route(route, route_keys)  # pass fn args\n           ~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^\n  File \"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py\", line 3004, in _call_route\n    route(router_middlewares=self._router_middlewares, app=self, route_arguments=route_arguments),\n    ~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^\n  File \"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py\", line 543, in __call__\n    return self._middleware_stack(app)\n           ~~~~~~~~~~~~~~~~~~~~~~^^^^^\n  File \"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py\", line 1494, in __call__\n    return self.current_middleware(app, self.next_middleware, **extra_kwargs)\n           ~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^\n  File \"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/middlewares/base.py\", line 121, in __call__\n    return self.handler(app, next_middleware)\n           ~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^\n  File \"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/middlewares/openapi_validation.py\", line 138, in handler\n    return next_middleware(app)\n  File \"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py\", line 1494, in __call__\n    return self.current_middleware(app, self.next_middleware, **extra_kwargs)\n           ~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^\n  File \"<scratch>/voc-datalake/lambda/shared/api.py\", line 373, in _app_clients_only\n    return next_middleware(app)\n  File \"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py\", line 1494, in __call__\n    return self.current_middleware(app, self.next_middleware, **extra_kwargs)\n           ~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^\n  File \"<scratch>/voc-datalake/lambda/shared/api.py\", line 382, in _redact_response_overrides\n    response = next_middleware(app)\n  File \"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py\", line 1494, in __call__\n    return self.current_middleware(app, self.next_middleware, **extra_kwargs)\n           ~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^\n  File \"<scratch>/voc-datalake/lambda/api/projects_handler.py\", line 597, in project_access_middleware\n    return next_middleware(app)\n  File \"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py\", line 1494, in __call__\n    return self.current_middleware(app, self.next_middleware, **extra_kwargs)\n           ~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^\n  File \"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/middlewares/base.py\", line 121, in __call__\n    return self.handler(app, next_middleware)\n           ~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^\n  File \"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/middlewares/openapi_validation.py\", line 299, in handler\n    response = next_middleware(app)\n  File \"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py\", line 1494, in __call__\n    return self.current_middleware(app, self.next_middleware, **extra_kwargs)\n           ~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^\n  File \"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py\", line 1624, in _registered_api_adapter\n    return app._to_response(next_middleware(**route_args))\n                            ~~~~~~~~~~~~~~~^^^^^^^^^^^^^^\n  File \"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/tracing/tracer.py\", line 712, in decorate\n    response = method(*args, **kwargs)\n  File \"<scratch>/voc-datalake/lambda/api/projects_handler.py\", line 962, in api_list_projects\n    return list_projects(_request_caller(), workspace=scope.workspace, membership=scope.membership)\n  File \"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/tracing/tracer.py\", line 712, in decorate\n    response = method(*args, **kwargs)\n  File \"<scratch>/voc-datalake/lambda/api/projects.py\", line 474, in list_projects\n    for item in _iter_project_index_rows(workspace):\n                ~~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^\n  File \"<scratch>/voc-datalake/lambda/shared/dynamo_paging.py\", line 27, in iter_query\n    response = table.query(**request)\n  File \"<home>/.local/share/uv/python/cpython-3.15.2-linux-aarch64-gnu/lib/python3.15/unittest/mock.py\", line 1176, in __call__\n    return self._mock_call(*args, **kwargs)\n           ~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^\n  File \"<home>/.local/share/uv/python/cpython-3.15.2-linux-aarch64-gnu/lib/python3.15/unittest/mock.py\", line 1180, in _mock_call\n    return self._execute_mock_call(*args, **kwargs)\n           ~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^\n  File \"<home>/.local/share/uv/python/cpython-3.15.2-linux-aarch64-gnu/lib/python3.15/unittest/mock.py\", line 1241, in _execute_mock_call\n    raise effect\nAssertionError: a projects-table read","exception_name":"AssertionError","stack_trace":{"type":"AssertionError","value":"a projects-table read","module":"builtins","frames":[{"file":"<scratch>/voc-datalake/lambda/api/projects_handler.py","line":6102,"function":"lambda_handler","statement":"result = app.resolve(event, context)"},{"file":"<scratch>/voc-datalake/lambda/shared/api.py","line":343,"function":"resolve","statement":"response = super().resolve(event, context)"},{"file":"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py","line":2652,"function":"resolve","statement":"response = self._build_response(self._resolve())"},{"file":"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py","line":2894,"function":"_resolve","statement":"return self._call_route(route, route_keys)  # pass fn args"},{"file":"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py","line":3004,"function":"_call_route","statement":"route(router_middlewares=self._router_middlewares, app=self, route_arguments=route_arguments),"},{"file":"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py","line":543,"function":"__call__","statement":"return self._middleware_stack(app)"},{"file":"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py","line":1494,"function":"__call__","statement":"return self.current_middleware(app, self.next_middleware, **extra_kwargs)"},{"file":"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/middlewares/base.py","line":121,"function":"__call__","statement":"return self.handler(app, next_middleware)"},{"file":"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/middlewares/openapi_validation.py","line":138,"function":"handler","statement":"return next_middleware(app)"},{"file":"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py","line":1494,"function":"__call__","statement":"return self.current_middleware(app, self.next_middleware, **extra_kwargs)"},{"file":"<scratch>/voc-datalake/lambda/shared/api.py","line":373,"function":"_app_clients_only","statement":"return next_middleware(app)"},{"file":"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py","line":1494,"function":"__call__","statement":"return self.current_middleware(app, self.next_middleware, **extra_kwargs)"},{"file":"<scratch>/voc-datalake/lambda/shared/api.py","line":382,"function":"_redact_response_overrides","statement":"response = next_middleware(app)"},{"file":"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py","line":1494,"function":"__call__","statement":"return self.current_middleware(app, self.next_middleware, **extra_kwargs)"},{"file":"<scratch>/voc-datalake/lambda/api/projects_handler.py","line":597,"function":"project_access_middleware","statement":"return next_middleware(app)"},{"file":"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py","line":1494,"function":"__call__","statement":"return self.current_middleware(app, self.next_middleware, **extra_kwargs)"},{"file":"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/middlewares/base.py","line":121,"function":"__call__","statement":"return self.handler(app, next_middleware)"},{"file":"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/middlewares/openapi_validation.py","line":299,"function":"handler","statement":"response = next_middleware(app)"},{"file":"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py","line":1494,"function":"__call__","statement":"return self.current_middleware(app, self.next_middleware, **extra_kwargs)"},{"file":"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py","line":1624,"function":"_registered_api_adapter","statement":"return app._to_response(next_middleware(**route_args))"},{"file":"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/tracing/tracer.py","line":712,"function":"decorate","statement":"response = method(*args, **kwargs)"},{"file":"<scratch>/voc-datalake/lambda/api/projects_handler.py","line":962,"function":"api_list_projects","statement":"return list_projects(_request_caller(), workspace=scope.workspace, membership=scope.membership)"},{"file":"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/tracing/tracer.py","line":712,"function":"decorate","statement":"response = method(*args, **kwargs)"},{"file":"<scratch>/voc-datalake/lambda/api/projects.py","line":474,"function":"list_projects","statement":"for item in _iter_project_index_rows(workspace):"},{"file":"<scratch>/voc-datalake/lambda/shared/dynamo_paging.py","line":27,"function":"iter_query","statement":"response = table.query(**request)"},{"file":"<home>/.local/share/uv/python/cpython-3.15.2-linux-aarch64-gnu/lib/python3.15/unittest/mock.py","line":1176,"function":"__call__","statement":"return self._mock_call(*args, **kwargs)"},{"file":"<home>/.local/share/uv/python/cpython-3.15.2-linux-aarch64-gnu/lib/python3.15/unittest/mock.py","line":1180,"function":"_mock_call","statement":"return self._execute_mock_call(*args, **kwargs)"},{"file":"<home>/.local/share/uv/python/cpython-3.15.2-linux-aarch64-gnu/lib/python3.15/unittest/mock.py","line":1241,"function":"_execute_mock_call","statement":"raise effect"}]}}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-06 12:00:00,653+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='263443752136928'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='263443752137600'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='263443752137936'>","cpu_ms":9.8,"wall_ms":9.8,"cpu_pct_of_allocation":691.0,"workspace_id":"DEPLOYMENT"}
{"_aws":{"Timestamp":1796558400653,"CloudWatchMetrics":[{"Namespace":"VoC","Dimensions":[["function_name","service"]],"Metrics":[{"Name":"ColdStart","Unit":"Count"}]}]},"function_name":"<MagicMock name='mock.lambda_context.function_name' id='263443752136928'>","service":"test-voc-api","ColdStart":[1.0]}
------------------------------ Captured log call -------------------------------
ERROR    aws_lambda_powertools.tracing.tracer:tracer.py:720 Exception received from 'projects.list_projects' method
Traceback (most recent call last):
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/tracing/tracer.py", line 712, in decorate
    response = method(*args, **kwargs)
  File "<scratch>/voc-datalake/lambda/api/projects.py", line 474, in list_projects
    for item in _iter_project_index_rows(workspace):
                ~~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^
  File "<scratch>/voc-datalake/lambda/shared/dynamo_paging.py", line 27, in iter_query
    response = table.query(**request)
  File "<home>/.local/share/uv/python/cpython-3.15.2-linux-aarch64-gnu/lib/python3.15/unittest/mock.py", line 1176, in __call__
    return self._mock_call(*args, **kwargs)
           ~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^
  File "<home>/.local/share/uv/python/cpython-3.15.2-linux-aarch64-gnu/lib/python3.15/unittest/mock.py", line 1180, in _mock_call
    return self._execute_mock_call(*args, **kwargs)
           ~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^
  File "<home>/.local/share/uv/python/cpython-3.15.2-linux-aarch64-gnu/lib/python3.15/unittest/mock.py", line 1241, in _execute_mock_call
    raise effect
AssertionError: a projects-table read
ERROR    aws_lambda_powertools.tracing.tracer:tracer.py:720 Exception received from 'projects_handler.api_list_projects' method
Traceback (most recent call last):
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/tracing/tracer.py", line 712, in decorate
    response = method(*args, **kwargs)
  File "<scratch>/voc-datalake/lambda/api/projects_handler.py", line 962, in api_list_projects
    return list_projects(_request_caller(), workspace=scope.workspace, membership=scope.membership)
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/tracing/tracer.py", line 712, in decorate
    response = method(*args, **kwargs)
  File "<scratch>/voc-datalake/lambda/api/projects.py", line 474, in list_projects
    for item in _iter_project_index_rows(workspace):
                ~~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^
  File "<scratch>/voc-datalake/lambda/shared/dynamo_paging.py", line 27, in iter_query
    response = table.query(**request)
  File "<home>/.local/share/uv/python/cpython-3.15.2-linux-aarch64-gnu/lib/python3.15/unittest/mock.py", line 1176, in __call__
    return self._mock_call(*args, **kwargs)
           ~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^
  File "<home>/.local/share/uv/python/cpython-3.15.2-linux-aarch64-gnu/lib/python3.15/unittest/mock.py", line 1180, in _mock_call
    return self._execute_mock_call(*args, **kwargs)
           ~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^
  File "<home>/.local/share/uv/python/cpython-3.15.2-linux-aarch64-gnu/lib/python3.15/unittest/mock.py", line 1241, in _execute_mock_call
    raise effect
AssertionError: a projects-table read
ERROR    aws_lambda_powertools.event_handler.api_gateway:api_gateway.py:3015 a projects-table read
Traceback (most recent call last):
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py", line 3004, in _call_route
    route(router_middlewares=self._router_middlewares, app=self, route_arguments=route_arguments),
    ~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py", line 543, in __call__
    return self._middleware_stack(app)
           ~~~~~~~~~~~~~~~~~~~~~~^^^^^
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py", line 1494, in __call__
    return self.current_middleware(app, self.next_middleware, **extra_kwargs)
           ~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/middlewares/base.py", line 121, in __call__
    return self.handler(app, next_middleware)
           ~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/middlewares/openapi_validation.py", line 138, in handler
    return next_middleware(app)
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py", line 1494, in __call__
    return self.current_middleware(app, self.next_middleware, **extra_kwargs)
           ~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<scratch>/voc-datalake/lambda/shared/api.py", line 373, in _app_clients_only
    return next_middleware(app)
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py", line 1494, in __call__
    return self.current_middleware(app, self.next_middleware, **extra_kwargs)
           ~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<scratch>/voc-datalake/lambda/shared/api.py", line 382, in _redact_response_overrides
    response = next_middleware(app)
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py", line 1494, in __call__
    return self.current_middleware(app, self.next_middleware, **extra_kwargs)
           ~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<scratch>/voc-datalake/lambda/api/projects_handler.py", line 597, in project_access_middleware
    return next_middleware(app)
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py", line 1494, in __call__
    return self.current_middleware(app, self.next_middleware, **extra_kwargs)
           ~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/middlewares/base.py", line 121, in __call__
    return self.handler(app, next_middleware)
           ~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/middlewares/openapi_validation.py", line 299, in handler
    response = next_middleware(app)
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py", line 1494, in __call__
    return self.current_middleware(app, self.next_middleware, **extra_kwargs)
           ~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py", line 1624, in _registered_api_adapter
    return app._to_response(next_middleware(**route_args))
                            ~~~~~~~~~~~~~~~^^^^^^^^^^^^^^
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/tracing/tracer.py", line 712, in decorate
    response = method(*args, **kwargs)
  File "<scratch>/voc-datalake/lambda/api/projects_handler.py", line 962, in api_list_projects
    return list_projects(_request_caller(), workspace=scope.workspace, membership=scope.membership)
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/tracing/tracer.py", line 712, in decorate
    response = method(*args, **kwargs)
  File "<scratch>/voc-datalake/lambda/api/projects.py", line 474, in list_projects
    for item in _iter_project_index_rows(workspace):
                ~~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^
  File "<scratch>/voc-datalake/lambda/shared/dynamo_paging.py", line 27, in iter_query
    response = table.query(**request)
  File "<home>/.local/share/uv/python/cpython-3.15.2-linux-aarch64-gnu/lib/python3.15/unittest/mock.py", line 1176, in __call__
    return self._mock_call(*args, **kwargs)
           ~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^
  File "<home>/.local/share/uv/python/cpython-3.15.2-linux-aarch64-gnu/lib/python3.15/unittest/mock.py", line 1180, in _mock_call
    return self._execute_mock_call(*args, **kwargs)
           ~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^
  File "<home>/.local/share/uv/python/cpython-3.15.2-linux-aarch64-gnu/lib/python3.15/unittest/mock.py", line 1241, in _execute_mock_call
    raise effect
AssertionError: a projects-table read
ERROR    test-voc-api:projects_handler.py:6107 Lambda handler error: a projects-table read
Traceback (most recent call last):
  File "<scratch>/voc-datalake/lambda/api/projects_handler.py", line 6102, in lambda_handler
    result = app.resolve(event, context)
  File "<scratch>/voc-datalake/lambda/shared/api.py", line 343, in resolve
    response = super().resolve(event, context)
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py", line 2652, in resolve
    response = self._build_response(self._resolve())
                                    ~~~~~~~~~~~~~^^
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py", line 2894, in _resolve
    return self._call_route(route, route_keys)  # pass fn args
           ~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py", line 3004, in _call_route
    route(router_middlewares=self._router_middlewares, app=self, route_arguments=route_arguments),
    ~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py", line 543, in __call__
    return self._middleware_stack(app)
           ~~~~~~~~~~~~~~~~~~~~~~^^^^^
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py", line 1494, in __call__
    return self.current_middleware(app, self.next_middleware, **extra_kwargs)
           ~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/middlewares/base.py", line 121, in __call__
    return self.handler(app, next_middleware)
           ~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/middlewares/openapi_validation.py", line 138, in handler
    return next_middleware(app)
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py", line 1494, in __call__
    return self.current_middleware(app, self.next_middleware, **extra_kwargs)
           ~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<scratch>/voc-datalake/lambda/shared/api.py", line 373, in _app_clients_only
    return next_middleware(app)
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py", line 1494, in __call__
    return self.current_middleware(app, self.next_middleware, **extra_kwargs)
           ~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<scratch>/voc-datalake/lambda/shared/api.py", line 382, in _redact_response_overrides
    response = next_middleware(app)
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py", line 1494, in __call__
    return self.current_middleware(app, self.next_middleware, **extra_kwargs)
           ~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<scratch>/voc-datalake/lambda/api/projects_handler.py", line 597, in project_access_middleware
    return next_middleware(app)
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py", line 1494, in __call__
    return self.current_middleware(app, self.next_middleware, **extra_kwargs)
           ~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/middlewares/base.py", line 121, in __call__
    return self.handler(app, next_middleware)
           ~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/middlewares/openapi_validation.py", line 299, in handler
    response = next_middleware(app)
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py", line 1494, in __call__
    return self.current_middleware(app, self.next_middleware, **extra_kwargs)
           ~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py", line 1624, in _registered_api_adapter
    return app._to_response(next_middleware(**route_args))
                            ~~~~~~~~~~~~~~~^^^^^^^^^^^^^^
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/tracing/tracer.py", line 712, in decorate
    response = method(*args, **kwargs)
  File "<scratch>/voc-datalake/lambda/api/projects_handler.py", line 962, in api_list_projects
    return list_projects(_request_caller(), workspace=scope.workspace, membership=scope.membership)
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/tracing/tracer.py", line 712, in decorate
    response = method(*args, **kwargs)
  File "<scratch>/voc-datalake/lambda/api/projects.py", line 474, in list_projects
    for item in _iter_project_index_rows(workspace):
                ~~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^
  File "<scratch>/voc-datalake/lambda/shared/dynamo_paging.py", line 27, in iter_query
    response = table.query(**request)
  File "<home>/.local/share/uv/python/cpython-3.15.2-linux-aarch64-gnu/lib/python3.15/unittest/mock.py", line 1176, in __call__
    return self._mock_call(*args, **kwargs)
           ~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^
  File "<home>/.local/share/uv/python/cpython-3.15.2-linux-aarch64-gnu/lib/python3.15/unittest/mock.py", line 1180, in _mock_call
    return self._execute_mock_call(*args, **kwargs)
           ~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^
  File "<home>/.local/share/uv/python/cpython-3.15.2-linux-aarch64-gnu/lib/python3.15/unittest/mock.py", line 1241, in _execute_mock_call
    raise effect
AssertionError: a projects-table read
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_project_routes_workspace.py::test_with_the_switch_on_a_request_naming_no_workspace_is_refused_before_any_read[GET /projects]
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

voc-datalake/lambda/api/test/test_project_routes_workspace.py .          [100%]

============================== 1 passed in 0.70s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_project_routes_workspace.py .          [100%]

============================== 1 passed in 0.69s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_project_routes_workspace.py .          [100%]

============================== 1 passed in 0.69s ===============================
```

## Reasons

- **Tests the item.** With the switch on a request naming no workspace is refused before any read.
- **Real path.** The real handler or route (`projects_handler`, `workspaces_handler`, the born row's custom resource) over the suites' moto worlds and stubbed clients; nothing of the rule under test mocked.
- **Not a tautology.** The expected statuses, codes, rows and outcomes are the test's literals, not values computed by the code under test.
- **Fails on the break.** With the break (with the switch on, a request that names no workspace is served the deployment's rows (no 409)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/227 on voc-lead's carry of voc-mp-e's S12a-2a, S12a-2b and M0c (at 1af767042, tree 18d7918d), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: on the train at 3a35cad73: 7.324.00 (3h-S4 part 2, a project's delete in a workspace) and its landing fixes changed this test's file or a test module it imports, so its digest moved; its assertions are unchanged. Where the recorded break no longer applied as written (the code around it moved), the same change was made again on today's code, and the diff above is that one. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Re-recorded at train 7's frozen f7af9095d (voc-mp-g's S7 series, 7.351.00 to 7.359.00, and its landing fixes moved this test's digest): the verdict's own break replayed on today's code, red at its assertion, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 16's frozen sha (43aa2230c): the entry moved with the S7 stack's and the landing fixes' edits to its test file or the files it reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
