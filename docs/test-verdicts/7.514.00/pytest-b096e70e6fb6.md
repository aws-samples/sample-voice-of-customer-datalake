---
item: 7.514.00
test: voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py::test_promote_refuses_the_public_header_as_it_refuses_the_member_one
digest: 47476c7622735414c2b858108b4ee969b82159d248dc6cef347122989da988e6
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-g/author
sha: ecf475a6b9eed8a5a65f6e4417f2c42d4dfe362c
tree: 4bba21eed95d3a62f8bb4655ec2d07238d9102fa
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
voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py:207: in test_promote_refuses_the_public_header_as_it_refuses_the_member_one
    assert (status, body['error']) == (400, NOT_IN_WORKSPACE_YET)
E   assert (500, 'Could ...lease retry.') == (400, "Promot...articipants.")
E     
E     At index 0 diff: 500 != 400
E     Use -v to get more diff
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-10 12:00:00,644+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='250888889117264'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='250888889118272'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='250888889118608'>","cpu_ms":12.5,"wall_ms":12.5,"cpu_pct_of_allocation":691.0,"workspace_id":"DEPLOYMENT"}
{"_aws":{"Timestamp":1796904000645,"CloudWatchMetrics":[{"Namespace":"VoC","Dimensions":[["function_name","service"]],"Metrics":[{"Name":"ColdStart","Unit":"Count"}]}]},"function_name":"<MagicMock name='mock.lambda_context.function_name' id='250888889117264'>","service":"test-voc-api","ColdStart":[1.0]}
------------------------------ Captured log call -------------------------------
ERROR    test-voc-api:gate_reads.py:25 Project access read failed
Traceback (most recent call last):
  File "<scratch>/voc-datalake/lambda/shared/gate_reads.py", line 23, in read_gate_item
    response = table.get_item(**get_item)
    response = action(self, *args, **kwargs)
    response = getattr(parent.meta.client, operation_name)(*args, **params)
    return self._make_api_call(operation_name, kwargs)
           ~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^
  File "<scratch>/voc-datalake/lambda/shared/test/strict_iam.py", line 128, in judged_call
    return original(self, operation_name, api_params)
    return func(*args, **kwargs)
    raise error_class(parsed_response, operation_name)
botocore.errorfactory.ResourceNotFoundException: An error occurred (ResourceNotFoundException) when calling the GetItem operation: Requested resource not found
ERROR    aws_lambda_powertools.tracing.tracer:tracer.py:720 Exception received from 'shared.feature_requests_routes.promote_request' method
Traceback (most recent call last):
  File "<scratch>/voc-datalake/lambda/shared/gate_reads.py", line 23, in read_gate_item
    response = table.get_item(**get_item)
    response = action(self, *args, **kwargs)
    response = getattr(parent.meta.client, operation_name)(*args, **params)
    return self._make_api_call(operation_name, kwargs)
           ~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^
  File "<scratch>/voc-datalake/lambda/shared/test/strict_iam.py", line 128, in judged_call
    return original(self, operation_name, api_params)
    return func(*args, **kwargs)
    raise error_class(parsed_response, operation_name)
botocore.errorfactory.ResourceNotFoundException: An error occurred (ResourceNotFoundException) when calling the GetItem operation: Requested resource not found

The above exception was the direct cause of the following exception:

Traceback (most recent call last):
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
    response = action(self, *args, **kwargs)
    response = getattr(parent.meta.client, operation_name)(*args, **params)
    return self._make_api_call(operation_name, kwargs)
           ~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^
  File "<scratch>/voc-datalake/lambda/shared/test/strict_iam.py", line 128, in judged_call
    return original(self, operation_name, api_params)
    return func(*args, **kwargs)
    raise error_class(parsed_response, operation_name)
botocore.errorfactory.ResourceNotFoundException: An error occurred (ResourceNotFoundException) when calling the GetItem operation: Requested resource not found

The above exception was the direct cause of the following exception:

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
  File "<scratch>/voc-datalake/lambda/shared/api.py", line 375, in _app_clients_only
    return next_middleware(app)
    return self.current_middleware(app, self.next_middleware, **extra_kwargs)
           ~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<scratch>/voc-datalake/lambda/shared/api.py", line 384, in _redact_response_overrides
    response = next_middleware(app)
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
============================== 1 failed in 0.74s ===============================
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

============================== 1 passed in 0.69s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py .   [100%]

============================== 1 passed in 0.69s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py .   [100%]

============================== 1 passed in 0.69s ===============================
```

## Reasons

Promote still acts only on the deployment's requests: the public header is its 400 (the one a member header to default gets), never the deployment's run, for the deployment's admin too. Real path: the engagement API through its handler (the boards' routes, shared/feature_boards_access.py and shared/workspace_routing.py's slug guard) over moto's tables with the cross-workspace suite's two seeded workspaces; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged by another evaluator on the helper's own patch; these breaks are mine, written here on the carried code.
- **Re-recorded** by voc-eval3/1: Moved at train 38's freeze (ecf475a6b, voc-lead's CodeQL fix staged: tree 4bba21ee): train 38's test changes (7.520.00's among them) moved the digest; the test and its Break unchanged. The Break above is the recorded one, replayed; the Red and Green above are this run's.
