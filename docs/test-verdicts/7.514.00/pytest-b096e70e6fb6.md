---
item: 7.514.00
test: voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py::test_promote_refuses_the_public_header_as_it_refuses_the_member_one
digest: 400ea454b19bd886a65a6d840b28f9c3dd6af0628805b465fbca0816058ce293
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-g/author
sha: 3fe4e1720de8947fbb9c07bf874800616e50cb44
tree: ce6e795515e61a649f60569b83625ee5d3213a41
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h, the feedback boards' workspace form, B3c-1 (voc-mp-g's B3 design, ~/reports/voc-mp-g-b3-design.md, Q1 and Q3 as recommended; on 7.513.00): the board routes' public way into a workspace.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py::test_promote_refuses_the_public_header_as_it_refuses_the_member_one
```

## Break

In `voc-datalake/lambda/shared/feature_boards_access.py`, `if names_a_workspace(event) or names_a_board_page(event):` became `if names_a_workspace(event):  # voc-eval3 break`. In my scratch tree at train 37's landing commit (16f6402a9, voc-mp-work's HEAD: the frozen a4ac625fb with voc-lead's landing fix); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/feature_boards_access.py b/voc-datalake/lambda/shared/feature_boards_access.py
--- a/voc-datalake/lambda/shared/feature_boards_access.py
+++ b/voc-datalake/lambda/shared/feature_boards_access.py
@@ -237,7 +237,7 @@
     not, reads the same 400, which says nothing of the workspace, and the route stays pending in the cross-workspace
     suite (it resolves none) until B2b-4 moves it. A public board page's ``X-Board-Workspace`` names one too
     (7.514.00), so it gets the same 400, never the deployment's Promote."""
-    if names_a_workspace(event) or names_a_board_page(event):
+    if names_a_workspace(event):  # voc-eval3 break
         raise ValidationError(NOT_IN_WORKSPACE_YET, code=NOT_PER_WORKSPACE_YET_CODE)
 
 
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_____ test_promote_refuses_the_public_header_as_it_refuses_the_member_one ______
voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py:209: in test_promote_refuses_the_public_header_as_it_refuses_the_member_one
    assert (status, body['error']) == (400, NOT_IN_WORKSPACE_YET)
E   assert (500, 'Could ...lease retry.') == (400, "Promot...articipants.")
E     
E     At index 0 diff: 500 != 400
E     Use -v to get more diff
----------------------------- Captured stdout call -----------------------------
{"level":"ERROR","location":"read_gate_item:25","message":"Project access read failed","timestamp":"2026-12-10 12:00:00,677+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='278147103337712'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='278147103338384'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='278147103338720'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='278147103339056'>","workspace_id":"DEPLOYMENT","exception":"Traceback (most recent call last):\n  File \"<scratch>/voc-datalake/lambda/shared/gate_reads.py\", line 23, in read_gate_item\n    response = table.get_item(**get_item)\n  File \"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/boto3/resources/factory.py\", line 581, in do_action\n    response = action(self, *args, **kwargs)\n  File \"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/boto3/resources/action.py\", line 88, in __call__\n    response = getattr(parent.meta.client, operation_name)(*args, **params)\n  File \"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/botocore/client.py\", line 606, in _api_call\n    return self._make_api_call(operation_name, kwargs)\n           ~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^\n  File \"<scratch>/voc-datalake/lambda/shared/test/strict_iam.py\", line 128, in judged_call\n    return original(self, operation_name, api_params)\n  File \"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/botocore/context.py\", line 123, in wrapper\n    return func(*args, **kwargs)\n  File \"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/botocore/client.py\", line 1094, in _make_api_call\n    raise error_class(parsed_response, operation_name)\nbotocore.errorfactory.ResourceNotFoundException: An error occurred (ResourceNotFoundException) when calling the GetItem operation: Requested resource not found","exception_name":"ResourceNotFoundException","stack_trace":{"type":"ResourceNotFoundException","value":"An error occurred (ResourceNotFoundException) when calling the GetItem operation: Requested resource not found","module":"botocore.errorfactory","frames":[{"file":"<scratch>/voc-datalake/lambda/shared/gate_reads.py","line":23,"function":"read_gate_item","statement":"response = table.get_item(**get_item)"},{"file":"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/boto3/resources/factory.py","line":581,"function":"do_action","statement":"response = action(self, *args, **kwargs)"},{"file":"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/boto3/resources/action.py","line":88,"function":"__call__","statement":"response = getattr(parent.meta.client, operation_name)(*args, **params)"},{"file":"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/botocore/client.py","line":606,"function":"_api_call","statement":"return self._make_api_call(operation_name, kwargs)"},{"file":"<scratch>/voc-datalake/lambda/shared/test/strict_iam.py","line":128,"function":"judged_call","statement":"return original(self, operation_name, api_params)"},{"file":"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/botocore/context.py","line":123,"function":"wrapper","statement":"return func(*args, **kwargs)"},{"file":"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/botocore/client.py","line":1094,"function":"_make_api_call","statement":"raise error_class(parsed_response, operation_name)"}]}}
{"level":"ERROR","location":"answer:444","message":"Service error: Could not verify project access. Please retry.","timestamp":"2026-12-10 12:00:00,683+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='278147103337712'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='278147103338384'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='278147103338720'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='278147103339056'>","workspace_id":"DEPLOYMENT","exception":"Traceback (most recent call last):\n  File \"<scratch>/voc-datalake/lambda/shared/gate_reads.py\", line 23, in read_gate_item\n    response = table.get_item(**get_item)\n  File \"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/boto3/resources/factory.py\", line 581, in do_action\n    response = action(self, *args, **kwargs)\n  File \"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/boto3/resources/action.py\", line 88, in __call__\n    response = getattr(parent.meta.client, operation_name)(*args, **params)\n  File \"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/botocore/client.py\", line 606, in _api_call\n    return self._make_api_call(operation_name, kwargs)\n           ~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^\n  File \"<scratch>/voc-datalake/lambda/shared/test/strict_iam.py\", line 128, in judged_call\n    return original(self, operation_name, api_params)\n  File \"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/botocore/context.py\", line 123, in wrapper\n    return func(*args, **kwargs)\n  File \"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/botocore/client.py\", line 1094, in _make_api_call\n    raise error_class(parsed_response, operation_name)\nbotocore.errorfactory.ResourceNotFoundException: An error occurred (ResourceNotFoundException) when calling the GetItem operation: Requested resource not found\n\nThe above exception was the direct cause of the following exception:\n\nTraceback (most recent call last):\n  File \"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py\", line 3019, in _call_route\n    route(router_middlewares=self._router_middlewares, app=self, route_arguments=route_arguments),\n    ~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^\n  File \"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py\", line 543, in __call__\n    return self._middleware_stack(app)\n           ~~~~~~~~~~~~~~~~~~~~~~^^^^^\n  File \"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py\", line 1509, in __call__\n    return self.current_middleware(app, self.next_middleware, **extra_kwargs)\n           ~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^\n  File \"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/middlewares/base.py\", line 121, in __call__\n    return self.handler(app, next_middleware)\n           ~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^\n  File \"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/middlewares/openapi_validation.py\", line 138, in handler\n    return next_middleware(app)\n  File \"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py\", line 1509, in __call__\n    return self.current_middleware(app, self.next_middleware, **extra_kwargs)\n           ~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^\n  File \"<scratch>/voc-datalake/lambda/shared/api.py\", line 375, in _app_clients_only\n    return next_middleware(app)\n  File \"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py\", line 1509, in __call__\n    return self.current_middleware(app, self.next_middleware, **extra_kwargs)\n           ~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^\n  File \"<scratch>/voc-datalake/lambda/shared/api.py\", line 384, in _redact_response_overrides\n    response = next_middleware(app)\n  File \"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py\", line 1509, in __call__\n    return self.current_middleware(app, self.next_middleware, **extra_kwargs)\n           ~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^\n  File \"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/middlewares/base.py\", line 121, in __call__\n    return self.handler(app, next_middleware)\n           ~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^\n  File \"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/middlewares/openapi_validation.py\", line 299, in handler\n    response = next_middleware(app)\n  File \"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py\", line 1509, in __call__\n    return self.current_middleware(app, self.next_middleware, **extra_kwargs)\n           ~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^\n  File \"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py\", line 1639, in _registered_api_adapter\n    return app._to_response(next_middleware(**route_args))\n                            ~~~~~~~~~~~~~~~^^^^^^^^^^^^^^\n  File \"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/tracing/tracer.py\", line 712, in decorate\n    response = method(*args, **kwargs)\n  File \"<scratch>/voc-datalake/lambda/shared/feature_requests_routes.py\", line 381, in promote_request\n    project_id = require_project_access(app.current_event.raw_event, body.get('project_id'), LEVEL_EDIT, workspace=None)\n  File \"<scratch>/voc-datalake/lambda/shared/engagement_identity.py\", line 123, in require_project_access\n    require_project_level(lambda: read_gate_meta(table, project_id, workspace=workspace), caller_from_event(event),\n    ~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^\n                          level, workspace=workspace, membership=None)\n                          ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^\n  File \"<scratch>/voc-datalake/lambda/shared/project_gate.py\", line 133, in require_project_level\n    _require_live_for_admin(read_meta, missing_message, reach_a_stopped_delete=reach_a_stopped_delete)\n    ~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^\n  File \"<scratch>/voc-datalake/lambda/shared/project_gate.py\", line 87, in _require_live_for_admin\n    meta = read_meta()\n  File \"<scratch>/voc-datalake/lambda/shared/engagement_identity.py\", line 123, in <lambda>\n    require_project_level(lambda: read_gate_meta(table, project_id, workspace=workspace), caller_from_event(event),\n                                  ~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^\n  File \"<scratch>/voc-datalake/lambda/shared/project_gate.py\", line 73, in read_gate_meta\n    return read_gate_item(\n        table, log_message='Project access read failed',\n        error_message='Could not verify project access. Please retry.',\n        **project_access.meta_gate_read(project_id, PROJECT_DELETION_ATTRIBUTE, workspace=workspace),\n    )\n  File \"<scratch>/voc-datalake/lambda/shared/gate_reads.py\", line 26, in read_gate_item\n    raise ServiceError(error_message) from exc\nshared.exceptions.ServiceError: Could not verify project access. Please retry.","exception_name":"ServiceError","stack_trace":{"type":"ServiceError","value":"Could not verify project access. Please retry.","module":"shared.exceptions","frames":[{"file":"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py","line":3019,"function":"_call_route","statement":"route(router_middlewares=self._router_middlewares, app=self, route_arguments=route_arguments),"},{"file":"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py","line":543,"function":"__call__","statement":"return self._middleware_stack(app)"},{"file":"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py","line":1509,"function":"__call__","statement":"return self.current_middleware(app, self.next_middleware, **extra_kwargs)"},{"file":"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/middlewares/base.py","line":121,"function":"__call__","statement":"return self.handler(app, next_middleware)"},{"file":"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/middlewares/openapi_validation.py","line":138,"function":"handler","statement":"return next_middleware(app)"},{"file":"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py","line":1509,"function":"__call__","statement":"return self.current_middleware(app, self.next_middleware, **extra_kwargs)"},{"file":"<scratch>/voc-datalake/lambda/shared/api.py","line":375,"function":"_app_clients_only","statement":"return next_middleware(app)"},{"file":"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py","line":1509,"function":"__call__","statement":"return self.current_middleware(app, self.next_middleware, **extra_kwargs)"},{"file":"<scratch>/voc-datalake/lambda/shared/api.py","line":384,"function":"_redact_response_overrides","statement":"response = next_middleware(app)"},{"file":"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py","line":1509,"function":"__call__","statement":"return self.current_middleware(app, self.next_middleware, **extra_kwargs)"},{"file":"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/middlewares/base.py","line":121,"function":"__call__","statement":"return self.handler(app, next_middleware)"},{"file":"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/middlewares/openapi_validation.py","line":299,"function":"handler","statement":"response = next_middleware(app)"},{"file":"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py","line":1509,"function":"__call__","statement":"return self.current_middleware(app, self.next_middleware, **extra_kwargs)"},{"file":"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py","line":1639,"function":"_registered_api_adapter","statement":"return app._to_response(next_middleware(**route_args))"},{"file":"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/tracing/tracer.py","line":712,"function":"decorate","statement":"response = method(*args, **kwargs)"},{"file":"<scratch>/voc-datalake/lambda/shared/feature_requests_routes.py","line":381,"function":"promote_request","statement":"project_id = require_project_access(app.current_event.raw_event, body.get('project_id'), LEVEL_EDIT, workspace=None)"},{"file":"<scratch>/voc-datalake/lambda/shared/engagement_identity.py","line":123,"function":"require_project_access","statement":"require_project_level(lambda: read_gate_meta(table, project_id, workspace=workspace), caller_from_event(event),"},{"file":"<scratch>/voc-datalake/lambda/shared/project_gate.py","line":133,"function":"require_project_level","statement":"_require_live_for_admin(read_meta, missing_message, reach_a_stopped_delete=reach_a_stopped_delete)"},{"file":"<scratch>/voc-datalake/lambda/shared/project_gate.py","line":87,"function":"_require_live_for_admin","statement":"meta = read_meta()"},{"file":"<scratch>/voc-datalake/lambda/shared/engagement_identity.py","line":123,"function":"<lambda>","statement":"require_project_level(lambda: read_gate_meta(table, project_id, workspace=workspace), caller_from_event(event),"},{"file":"<scratch>/voc-datalake/lambda/shared/project_gate.py","line":73,"function":"read_gate_meta","statement":"return read_gate_item("},{"file":"<scratch>/voc-datalake/lambda/shared/gate_reads.py","line":26,"function":"read_gate_item","statement":"raise ServiceError(error_message) from exc"}]}}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-10 12:00:00,688+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='278147103337712'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='278147103338720'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='278147103339056'>","cpu_ms":13.6,"wall_ms":16.0,"cpu_pct_of_allocation":586.1,"workspace_id":"DEPLOYMENT"}
{"_aws":{"Timestamp":1796904000688,"CloudWatchMetrics":[{"Namespace":"VoC","Dimensions":[["function_name","service"]],"Metrics":[{"Name":"ColdStart","Unit":"Count"}]}]},"function_name":"<MagicMock name='mock.lambda_context.function_name' id='278147103337712'>","service":"test-voc-api","ColdStart":[1.0]}
------------------------------ Captured log call -------------------------------
ERROR    test-voc-api:gate_reads.py:25 Project access read failed
Traceback (most recent call last):
  File "<scratch>/voc-datalake/lambda/shared/gate_reads.py", line 23, in read_gate_item
    response = table.get_item(**get_item)
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/boto3/resources/factory.py", line 581, in do_action
    response = action(self, *args, **kwargs)
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/boto3/resources/action.py", line 88, in __call__
    response = getattr(parent.meta.client, operation_name)(*args, **params)
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/botocore/client.py", line 606, in _api_call
    return self._make_api_call(operation_name, kwargs)
           ~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^
  File "<scratch>/voc-datalake/lambda/shared/test/strict_iam.py", line 128, in judged_call
    return original(self, operation_name, api_params)
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/botocore/context.py", line 123, in wrapper
    return func(*args, **kwargs)
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/botocore/client.py", line 1094, in _make_api_call
    raise error_class(parsed_response, operation_name)
botocore.errorfactory.ResourceNotFoundException: An error occurred (ResourceNotFoundException) when calling the GetItem operation: Requested resource not found
ERROR    aws_lambda_powertools.tracing.tracer:tracer.py:720 Exception received from 'shared.feature_requests_routes.promote_request' method
Traceback (most recent call last):
  File "<scratch>/voc-datalake/lambda/shared/gate_reads.py", line 23, in read_gate_item
    response = table.get_item(**get_item)
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/boto3/resources/factory.py", line 581, in do_action
    response = action(self, *args, **kwargs)
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/boto3/resources/action.py", line 88, in __call__
    response = getattr(parent.meta.client, operation_name)(*args, **params)
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/botocore/client.py", line 606, in _api_call
    return self._make_api_call(operation_name, kwargs)
           ~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^
  File "<scratch>/voc-datalake/lambda/shared/test/strict_iam.py", line 128, in judged_call
    return original(self, operation_name, api_params)
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/botocore/context.py", line 123, in wrapper
    return func(*args, **kwargs)
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/botocore/client.py", line 1094, in _make_api_call
    raise error_class(parsed_response, operation_name)
botocore.errorfactory.ResourceNotFoundException: An error occurred (ResourceNotFoundException) when calling the GetItem operation: Requested resource not found

The above exception was the direct cause of the following exception:

Traceback (most recent call last):
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/tracing/tracer.py", line 712, in decorate
    response = method(*args, **kwargs)
  File "<scratch>/voc-datalake/lambda/shared/feature_requests_routes.py", line 381, in promote_request
    project_id = require_project_access(app.current_event.raw_event, body.get('project_id'), LEVEL_EDIT, workspace=None)
  File "<scratch>/voc-datalake/lambda/shared/engagement_identity.py", line 123, in require_project_access
    require_project_level(lambda: read_gate_meta(table, project_id, workspace=workspace), caller_from_event(event),
    ~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
                          level, workspace=workspace, membership=None)
                          ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<scratch>/voc-datalake/lambda/shared/project_gate.py", line 133, in require_project_level
    _require_live_for_admin(read_meta, missing_message, reach_a_stopped_delete=reach_a_stopped_delete)
    ~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<scratch>/voc-datalake/lambda/shared/project_gate.py", line 87, in _require_live_for_admin
    meta = read_meta()
  File "<scratch>/voc-datalake/lambda/shared/engagement_identity.py", line 123, in <lambda>
    require_project_level(lambda: read_gate_meta(table, project_id, workspace=workspace), caller_from_event(event),
                                  ~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<scratch>/voc-datalake/lambda/shared/project_gate.py", line 73, in read_gate_meta
    return read_gate_item(
        table, log_message='Project access read failed',
        error_message='Could not verify project access. Please retry.',
        **project_access.meta_gate_read(project_id, PROJECT_DELETION_ATTRIBUTE, workspace=workspace),
    )
  File "<scratch>/voc-datalake/lambda/shared/gate_reads.py", line 26, in read_gate_item
    raise ServiceError(error_message) from exc
shared.exceptions.ServiceError: Could not verify project access. Please retry.
ERROR    test-voc-api:api.py:444 Service error: Could not verify project access. Please retry.
Traceback (most recent call last):
  File "<scratch>/voc-datalake/lambda/shared/gate_reads.py", line 23, in read_gate_item
    response = table.get_item(**get_item)
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/boto3/resources/factory.py", line 581, in do_action
    response = action(self, *args, **kwargs)
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/boto3/resources/action.py", line 88, in __call__
    response = getattr(parent.meta.client, operation_name)(*args, **params)
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/botocore/client.py", line 606, in _api_call
    return self._make_api_call(operation_name, kwargs)
           ~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^
  File "<scratch>/voc-datalake/lambda/shared/test/strict_iam.py", line 128, in judged_call
    return original(self, operation_name, api_params)
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/botocore/context.py", line 123, in wrapper
    return func(*args, **kwargs)
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/botocore/client.py", line 1094, in _make_api_call
    raise error_class(parsed_response, operation_name)
botocore.errorfactory.ResourceNotFoundException: An error occurred (ResourceNotFoundException) when calling the GetItem operation: Requested resource not found

The above exception was the direct cause of the following exception:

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
  File "<scratch>/voc-datalake/lambda/shared/api.py", line 375, in _app_clients_only
    return next_middleware(app)
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py", line 1509, in __call__
    return self.current_middleware(app, self.next_middleware, **extra_kwargs)
           ~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<scratch>/voc-datalake/lambda/shared/api.py", line 384, in _redact_response_overrides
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
  File "<scratch>/voc-datalake/lambda/shared/feature_requests_routes.py", line 381, in promote_request
    project_id = require_project_access(app.current_event.raw_event, body.get('project_id'), LEVEL_EDIT, workspace=None)
  File "<scratch>/voc-datalake/lambda/shared/engagement_identity.py", line 123, in require_project_access
    require_project_level(lambda: read_gate_meta(table, project_id, workspace=workspace), caller_from_event(event),
    ~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
                          level, workspace=workspace, membership=None)
                          ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<scratch>/voc-datalake/lambda/shared/project_gate.py", line 133, in require_project_level
    _require_live_for_admin(read_meta, missing_message, reach_a_stopped_delete=reach_a_stopped_delete)
    ~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<scratch>/voc-datalake/lambda/shared/project_gate.py", line 87, in _require_live_for_admin
    meta = read_meta()
  File "<scratch>/voc-datalake/lambda/shared/engagement_identity.py", line 123, in <lambda>
    require_project_level(lambda: read_gate_meta(table, project_id, workspace=workspace), caller_from_event(event),
                                  ~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<scratch>/voc-datalake/lambda/shared/project_gate.py", line 73, in read_gate_meta
    return read_gate_item(
        table, log_message='Project access read failed',
        error_message='Could not verify project access. Please retry.',
        **project_access.meta_gate_read(project_id, PROJECT_DELETION_ATTRIBUTE, workspace=workspace),
    )
  File "<scratch>/voc-datalake/lambda/shared/gate_reads.py", line 26, in read_gate_item
    raise ServiceError(error_message) from exc
shared.exceptions.ServiceError: Could not verify project access. Please retry.
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py::test_promote_refuses_the_public_header_as_it_refuses_the_member_one
============================== 1 failed in 0.79s ===============================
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

voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py .   [100%]

============================== 1 passed in 0.74s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py .   [100%]

============================== 1 passed in 0.74s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py .   [100%]

============================== 1 passed in 0.75s ===============================
```

## Reasons

Promote still acts only on the deployment's requests: the public header is its 400 (the one a member header to default gets), never the deployment's run, for the deployment's admin too. Real path: the engagement API through its handler (the boards' routes, shared/feature_boards_access.py and shared/workspace_routing.py's slug guard) over moto's tables with the cross-workspace suite's two seeded workspaces; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged by another evaluator on the helper's own patch; these breaks are mine, written here on the carried code.
- **Re-recorded** by voc-eval3/1: Moved at train 38's freeze (ecf475a6b, voc-lead's CodeQL fix staged: tree 4bba21ee): train 38's test changes (7.520.00's among them) moved the digest; the test and its Break unchanged. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 39's freeze (b00a9ee68, voc-lead's landing fix staged: tree 529f652d): train 39's test changes moved the digest; the test and its Break unchanged. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 44's freeze (3fe4e1720): train 44's test changes moved the digest; the test and its Break unchanged. The Break above is the recorded one, replayed; the Red and Green above are this run's.
