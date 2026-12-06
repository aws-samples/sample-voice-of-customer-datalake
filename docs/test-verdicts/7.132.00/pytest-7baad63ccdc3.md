---
item: 7.132.00
test: voc-datalake/lambda/api/test/test_review_links_workspace.py::test_a_link_of_a_workspace_not_active_is_gone_before_its_row_is_read[deleting]
digest: a08b6797dfe6584933f30bda8fc89531ca7fe496f8484be6b30c43fedcbed401
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-d/author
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

A document's review link and its reviewers take the request's workspace (3h-S5 part 2): with the seam on, a member makes, reads and revokes the link of their workspace's document there only (the deployment keeps a routing row naming the workspace); a reviewer opening a workspace's link reads and comments on that workspace's document only, and only while the workspace is active; a link of a workspace being deleted is gone before its row is read; the board's sign-up trigger admits a workspace link's audience only while the workspace is active, reading the link from that workspace. With the seam off, as in every deployment until the flip, every link is the deployment's as before.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_review_links_workspace.py::test_a_link_of_a_workspace_not_active_is_gone_before_its_row_is_read[deleting]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at cf863f02f, the carry's base.
voc-mp-i's working tree (the change unstaged on c9f771fc1; the `tree` above is that index's, since nothing was staged),
on Python 3.15.2. Recorded at 6f8c7adfb as the author asked. The author's tree was not edited.

## Break

`require_share_for` no longer checks the routed workspace's status before reading its link.

```diff
diff --git a/voc-datalake/lambda/shared/document_share.py b/voc-datalake/lambda/shared/document_share.py
--- a/voc-datalake/lambda/shared/document_share.py
+++ b/voc-datalake/lambda/shared/document_share.py
@@ -366,7 +366,7 @@
         raise NotFoundError(LINK_GONE)
     share, workspace = read_share_route(table, share_id)
     if workspace is not None:
-        if workspace_active is None or not workspace_active(workspace):
+        if False:
             raise NotFoundError(LINK_GONE)
         share = routed_share(share_id, _get(table, review_link_key(share_id, workspace=workspace), workspace))
     if share is None or not share_admits(share, email_lc, _now_epoch()):
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_ test_a_link_of_a_workspace_not_active_is_gone_before_its_row_is_read[deleting] _
voc-datalake/lambda/api/test/test_review_links_workspace.py:202: in test_a_link_of_a_workspace_not_active_is_gone_before_its_row_is_read
    assert _review(world, share_id) == LINK_GONE
E   AssertionError: assert (500, {'error...r occurred.'}) == (404, {'succe... turned off'})
E     
E     At index 0 diff: 500 != 404
E     Use -v to get more diff
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"lambda_handler:6104","message":"Returning response","timestamp":"2026-12-06 12:00:00,687+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='279158116077920'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='279158076239088'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='279158076235392'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='279158076234384'>","status_code":200,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-06 12:00:00,688+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='279158116077920'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='279158076235392'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='279158076234384'>","cpu_ms":17.2,"wall_ms":17.2,"cpu_pct_of_allocation":691.0,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"_aws":{"Timestamp":1796558400688,"CloudWatchMetrics":[{"Namespace":"VoC","Dimensions":[["function_name","service"]],"Metrics":[{"Name":"ColdStart","Unit":"Count"}]}]},"function_name":"<MagicMock name='mock.lambda_context.function_name' id='279158116077920'>","service":"test-voc-api","ColdStart":[1.0]}
{"level":"ERROR","location":"lambda_handler:6107","message":"Lambda handler error: a workspace row was read: {'pk': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#DOCSHARE#shr_4b0aa713edb7481d6a7d059674f64de7', 'sk': 'META'}\nassert WorkspaceScope(ws='ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8') is None","timestamp":"2026-12-06 12:00:00,708+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='279158116077920'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='279158076239088'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='279158076235392'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='279158076234384'>","workspace_id":"UNATTRIBUTED","exception":"Traceback (most recent call last):\n  File \"<scratch>/voc-datalake/lambda/api/projects_handler.py\", line 6102, in lambda_handler\n    result = app.resolve(event, context)\n  File \"<scratch>/voc-datalake/lambda/shared/api.py\", line 343, in resolve\n    response = super().resolve(event, context)\n  File \"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py\", line 2652, in resolve\n    response = self._build_response(self._resolve())\n                                    ~~~~~~~~~~~~~^^\n  File \"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py\", line 2894, in _resolve\n    return self._call_route(route, route_keys)  # pass fn args\n           ~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^\n  File \"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py\", line 3004, in _call_route\n    route(router_middlewares=self._router_middlewares, app=self, route_arguments=route_arguments),\n    ~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^\n  File \"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py\", line 543, in __call__\n    return self._middleware_stack(app)\n           ~~~~~~~~~~~~~~~~~~~~~~^^^^^\n  File \"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py\", line 1494, in __call__\n    return self.current_middleware(app, self.next_middleware, **extra_kwargs)\n           ~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^\n  File \"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/middlewares/base.py\", line 121, in __call__\n    return self.handler(app, next_middleware)\n           ~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^\n  File \"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/middlewares/openapi_validation.py\", line 138, in handler\n    return next_middleware(app)\n  File \"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py\", line 1494, in __call__\n    return self.current_middleware(app, self.next_middleware, **extra_kwargs)\n           ~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^\n  File \"<scratch>/voc-datalake/lambda/shared/api.py\", line 373, in _app_clients_only\n    return next_middleware(app)\n  File \"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py\", line 1494, in __call__\n    return self.current_middleware(app, self.next_middleware, **extra_kwargs)\n           ~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^\n  File \"<scratch>/voc-datalake/lambda/shared/api.py\", line 382, in _redact_response_overrides\n    response = next_middleware(app)\n  File \"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py\", line 1494, in __call__\n    return self.current_middleware(app, self.next_middleware, **extra_kwargs)\n           ~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^\n  File \"<scratch>/voc-datalake/lambda/api/projects_handler.py\", line 597, in project_access_middleware\n    return next_middleware(app)\n  File \"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py\", line 1494, in __call__\n    return self.current_middleware(app, self.next_middleware, **extra_kwargs)\n           ~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^\n  File \"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/middlewares/base.py\", line 121, in __call__\n    return self.handler(app, next_middleware)\n           ~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^\n  File \"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/middlewares/openapi_validation.py\", line 299, in handler\n    response = next_middleware(app)\n  File \"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py\", line 1494, in __call__\n    return self.current_middleware(app, self.next_middleware, **extra_kwargs)\n           ~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^\n  File \"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py\", line 1624, in _registered_api_adapter\n    return app._to_response(next_middleware(**route_args))\n                            ~~~~~~~~~~~~~~~^^^^^^^^^^^^^^\n  File \"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/tracing/tracer.py\", line 712, in decorate\n    response = method(*args, **kwargs)\n  File \"<scratch>/voc-datalake/lambda/shared/document_review_routes.py\", line 305, in get_review\n    viewer, share, workspace = _reviewer(share_id)\n                               ~~~~~~~~~^^^^^^^^^^\n  File \"<scratch>/voc-datalake/lambda/shared/document_review_routes.py\", line 282, in _reviewer\n    share, workspace = document_share.require_share_for(_table(), share_id, viewer.email,\n                       ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^\n                                                        workspace_active=_workspace_active)\n                                                        ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^\n  File \"<scratch>/voc-datalake/lambda/shared/document_share.py\", line 371, in require_share_for\n    share = routed_share(share_id, _get(table, review_link_key(share_id, workspace=workspace), workspace))\n                                   ~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^\n  File \"<home>/.local/share/uv/python/cpython-3.15.2-linux-aarch64-gnu/lib/python3.15/unittest/mock.py\", line 1176, in __call__\n    return self._mock_call(*args, **kwargs)\n           ~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^\n  File \"<home>/.local/share/uv/python/cpython-3.15.2-linux-aarch64-gnu/lib/python3.15/unittest/mock.py\", line 1180, in _mock_call\n    return self._execute_mock_call(*args, **kwargs)\n           ~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^\n  File \"<home>/.local/share/uv/python/cpython-3.15.2-linux-aarch64-gnu/lib/python3.15/unittest/mock.py\", line 1247, in _execute_mock_call\n    result = effect(*args, **kwargs)\n  File \"<scratch>/voc-datalake/lambda/api/test/test_review_links_workspace.py\", line 210, in guarded\n    assert workspace is None, f'a workspace row was read: {key}'\nAssertionError: a workspace row was read: {'pk': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#DOCSHARE#shr_4b0aa713edb7481d6a7d059674f64de7', 'sk': 'META'}\nassert WorkspaceScope(ws='ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8') is None","exception_name":"AssertionError","stack_trace":{"type":"AssertionError","value":"a workspace row was read: {'pk': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#DOCSHARE#shr_4b0aa713edb7481d6a7d059674f64de7', 'sk': 'META'}\nassert WorkspaceScope(ws='ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8') is None","module":"builtins","frames":[{"file":"<scratch>/voc-datalake/lambda/api/projects_handler.py","line":6102,"function":"lambda_handler","statement":"result = app.resolve(event, context)"},{"file":"<scratch>/voc-datalake/lambda/shared/api.py","line":343,"function":"resolve","statement":"response = super().resolve(event, context)"},{"file":"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py","line":2652,"function":"resolve","statement":"response = self._build_response(self._resolve())"},{"file":"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py","line":2894,"function":"_resolve","statement":"return self._call_route(route, route_keys)  # pass fn args"},{"file":"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py","line":3004,"function":"_call_route","statement":"route(router_middlewares=self._router_middlewares, app=self, route_arguments=route_arguments),"},{"file":"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py","line":543,"function":"__call__","statement":"return self._middleware_stack(app)"},{"file":"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py","line":1494,"function":"__call__","statement":"return self.current_middleware(app, self.next_middleware, **extra_kwargs)"},{"file":"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/middlewares/base.py","line":121,"function":"__call__","statement":"return self.handler(app, next_middleware)"},{"file":"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/middlewares/openapi_validation.py","line":138,"function":"handler","statement":"return next_middleware(app)"},{"file":"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py","line":1494,"function":"__call__","statement":"return self.current_middleware(app, self.next_middleware, **extra_kwargs)"},{"file":"<scratch>/voc-datalake/lambda/shared/api.py","line":373,"function":"_app_clients_only","statement":"return next_middleware(app)"},{"file":"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py","line":1494,"function":"__call__","statement":"return self.current_middleware(app, self.next_middleware, **extra_kwargs)"},{"file":"<scratch>/voc-datalake/lambda/shared/api.py","line":382,"function":"_redact_response_overrides","statement":"response = next_middleware(app)"},{"file":"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py","line":1494,"function":"__call__","statement":"return self.current_middleware(app, self.next_middleware, **extra_kwargs)"},{"file":"<scratch>/voc-datalake/lambda/api/projects_handler.py","line":597,"function":"project_access_middleware","statement":"return next_middleware(app)"},{"file":"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py","line":1494,"function":"__call__","statement":"return self.current_middleware(app, self.next_middleware, **extra_kwargs)"},{"file":"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/middlewares/base.py","line":121,"function":"__call__","statement":"return self.handler(app, next_middleware)"},{"file":"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/middlewares/openapi_validation.py","line":299,"function":"handler","statement":"response = next_middleware(app)"},{"file":"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py","line":1494,"function":"__call__","statement":"return self.current_middleware(app, self.next_middleware, **extra_kwargs)"},{"file":"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py","line":1624,"function":"_registered_api_adapter","statement":"return app._to_response(next_middleware(**route_args))"},{"file":"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/tracing/tracer.py","line":712,"function":"decorate","statement":"response = method(*args, **kwargs)"},{"file":"<scratch>/voc-datalake/lambda/shared/document_review_routes.py","line":305,"function":"get_review","statement":"viewer, share, workspace = _reviewer(share_id)"},{"file":"<scratch>/voc-datalake/lambda/shared/document_review_routes.py","line":282,"function":"_reviewer","statement":"share, workspace = document_share.require_share_for(_table(), share_id, viewer.email,"},{"file":"<scratch>/voc-datalake/lambda/shared/document_share.py","line":371,"function":"require_share_for","statement":"share = routed_share(share_id, _get(table, review_link_key(share_id, workspace=workspace), workspace))"},{"file":"<home>/.local/share/uv/python/cpython-3.15.2-linux-aarch64-gnu/lib/python3.15/unittest/mock.py","line":1176,"function":"__call__","statement":"return self._mock_call(*args, **kwargs)"},{"file":"<home>/.local/share/uv/python/cpython-3.15.2-linux-aarch64-gnu/lib/python3.15/unittest/mock.py","line":1180,"function":"_mock_call","statement":"return self._execute_mock_call(*args, **kwargs)"},{"file":"<home>/.local/share/uv/python/cpython-3.15.2-linux-aarch64-gnu/lib/python3.15/unittest/mock.py","line":1247,"function":"_execute_mock_call","statement":"result = effect(*args, **kwargs)"},{"file":"<scratch>/voc-datalake/lambda/api/test/test_review_links_workspace.py","line":210,"function":"guarded","statement":"assert workspace is None, f'a workspace row was read: {key}'"}]}}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-06 12:00:00,712+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='279158116077920'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='279158076235392'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='279158076234384'>","cpu_ms":10.1,"wall_ms":10.1,"cpu_pct_of_allocation":691.0,"workspace_id":"UNATTRIBUTED"}
------------------------------ Captured log call -------------------------------
INFO     test-voc-api:projects_handler.py:6104 Returning response
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
ERROR    aws_lambda_powertools.tracing.tracer:tracer.py:720 Exception received from 'shared.document_review_routes.get_review' method
Traceback (most recent call last):
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/tracing/tracer.py", line 712, in decorate
    response = method(*args, **kwargs)
  File "<scratch>/voc-datalake/lambda/shared/document_review_routes.py", line 305, in get_review
    viewer, share, workspace = _reviewer(share_id)
                               ~~~~~~~~~^^^^^^^^^^
  File "<scratch>/voc-datalake/lambda/shared/document_review_routes.py", line 282, in _reviewer
    share, workspace = document_share.require_share_for(_table(), share_id, viewer.email,
                       ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
                                                        workspace_active=_workspace_active)
                                                        ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<scratch>/voc-datalake/lambda/shared/document_share.py", line 371, in require_share_for
    share = routed_share(share_id, _get(table, review_link_key(share_id, workspace=workspace), workspace))
                                   ~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<home>/.local/share/uv/python/cpython-3.15.2-linux-aarch64-gnu/lib/python3.15/unittest/mock.py", line 1176, in __call__
    return self._mock_call(*args, **kwargs)
           ~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^
  File "<home>/.local/share/uv/python/cpython-3.15.2-linux-aarch64-gnu/lib/python3.15/unittest/mock.py", line 1180, in _mock_call
    return self._execute_mock_call(*args, **kwargs)
           ~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^
  File "<home>/.local/share/uv/python/cpython-3.15.2-linux-aarch64-gnu/lib/python3.15/unittest/mock.py", line 1247, in _execute_mock_call
    result = effect(*args, **kwargs)
  File "<scratch>/voc-datalake/lambda/api/test/test_review_links_workspace.py", line 210, in guarded
    assert workspace is None, f'a workspace row was read: {key}'
AssertionError: a workspace row was read: {'pk': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#DOCSHARE#shr_4b0aa713edb7481d6a7d059674f64de7', 'sk': 'META'}
assert WorkspaceScope(ws='ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8') is None
ERROR    aws_lambda_powertools.event_handler.api_gateway:api_gateway.py:3015 a workspace row was read: {'pk': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#DOCSHARE#shr_4b0aa713edb7481d6a7d059674f64de7', 'sk': 'META'}
assert WorkspaceScope(ws='ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8') is None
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
  File "<scratch>/voc-datalake/lambda/shared/document_review_routes.py", line 305, in get_review
    viewer, share, workspace = _reviewer(share_id)
                               ~~~~~~~~~^^^^^^^^^^
  File "<scratch>/voc-datalake/lambda/shared/document_review_routes.py", line 282, in _reviewer
    share, workspace = document_share.require_share_for(_table(), share_id, viewer.email,
                       ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
                                                        workspace_active=_workspace_active)
                                                        ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<scratch>/voc-datalake/lambda/shared/document_share.py", line 371, in require_share_for
    share = routed_share(share_id, _get(table, review_link_key(share_id, workspace=workspace), workspace))
                                   ~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<home>/.local/share/uv/python/cpython-3.15.2-linux-aarch64-gnu/lib/python3.15/unittest/mock.py", line 1176, in __call__
    return self._mock_call(*args, **kwargs)
           ~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^
  File "<home>/.local/share/uv/python/cpython-3.15.2-linux-aarch64-gnu/lib/python3.15/unittest/mock.py", line 1180, in _mock_call
    return self._execute_mock_call(*args, **kwargs)
           ~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^
  File "<home>/.local/share/uv/python/cpython-3.15.2-linux-aarch64-gnu/lib/python3.15/unittest/mock.py", line 1247, in _execute_mock_call
    result = effect(*args, **kwargs)
  File "<scratch>/voc-datalake/lambda/api/test/test_review_links_workspace.py", line 210, in guarded
    assert workspace is None, f'a workspace row was read: {key}'
AssertionError: a workspace row was read: {'pk': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#DOCSHARE#shr_4b0aa713edb7481d6a7d059674f64de7', 'sk': 'META'}
assert WorkspaceScope(ws='ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8') is None
ERROR    test-voc-api:projects_handler.py:6107 Lambda handler error: a workspace row was read: {'pk': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#DOCSHARE#shr_4b0aa713edb7481d6a7d059674f64de7', 'sk': 'META'}
assert WorkspaceScope(ws='ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8') is None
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
  File "<scratch>/voc-datalake/lambda/shared/document_review_routes.py", line 305, in get_review
    viewer, share, workspace = _reviewer(share_id)
                               ~~~~~~~~~^^^^^^^^^^
  File "<scratch>/voc-datalake/lambda/shared/document_review_routes.py", line 282, in _reviewer
    share, workspace = document_share.require_share_for(_table(), share_id, viewer.email,
                       ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
                                                        workspace_active=_workspace_active)
                                                        ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<scratch>/voc-datalake/lambda/shared/document_share.py", line 371, in require_share_for
    share = routed_share(share_id, _get(table, review_link_key(share_id, workspace=workspace), workspace))
                                   ~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<home>/.local/share/uv/python/cpython-3.15.2-linux-aarch64-gnu/lib/python3.15/unittest/mock.py", line 1176, in __call__
    return self._mock_call(*args, **kwargs)
           ~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^
  File "<home>/.local/share/uv/python/cpython-3.15.2-linux-aarch64-gnu/lib/python3.15/unittest/mock.py", line 1180, in _mock_call
    return self._execute_mock_call(*args, **kwargs)
           ~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^
  File "<home>/.local/share/uv/python/cpython-3.15.2-linux-aarch64-gnu/lib/python3.15/unittest/mock.py", line 1247, in _execute_mock_call
    result = effect(*args, **kwargs)
  File "<scratch>/voc-datalake/lambda/api/test/test_review_links_workspace.py", line 210, in guarded
    assert workspace is None, f'a workspace row was read: {key}'
AssertionError: a workspace row was read: {'pk': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#DOCSHARE#shr_4b0aa713edb7481d6a7d059674f64de7', 'sk': 'META'}
assert WorkspaceScope(ws='ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8') is None
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_review_links_workspace.py::test_a_link_of_a_workspace_not_active_is_gone_before_its_row_is_read[deleting]
============================== 1 failed in 0.81s ===============================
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

voc-datalake/lambda/api/test/test_review_links_workspace.py .            [100%]

============================== 1 passed in 0.79s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_review_links_workspace.py .            [100%]

============================== 1 passed in 0.80s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_review_links_workspace.py .            [100%]

============================== 1 passed in 0.79s ===============================
```

## Reasons

- **Tests the item.** A link of a workspace being deleted must be the one 404 of a link turned off, before its row is read. Broken, the read goes on and fails (500) (line 200).
- **Real path.** The routes run end to end over a moto table (the store edge), the seam's `RESOLVE` turned on by the
  fixture; the trigger runs its handler over moto tables; the key test compares the product's own functions.
- **Not a tautology.** Statuses, keys and rows are literals or read back from the tables.
- **Stable.** Green 3/3 after the restore (and the seven suites of this change, 200 passed, before the breaks); no
  clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Re-recorded** by voc-eval/145 on voc-lead's carry of voc-mp-e's 19987656c as 7.237.00 (tree 9f0816e9, at cf863f02f): S8-5b's workspace threading changed this test's file, which moved its digest; the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/220 on voc-lead's carry of voc-mp-e's 3h-S12a-1 as 7.294.00 (tree 8aeb3bca, at 2c21dbb4c): its file or one it imports changed (the projects' switch: the request scope and its fixtures), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/221 on voc-lead's carry of voc-mp-e's 3h-S12a-1 as 7.294.00 (tree 70fee7cb, at 2c21dbb4c): its file or one it imports changed (the projects' switch and its landing fix: the request scope, its refusal's sentence and fixtures), which moved its digest. The Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree 3ae5d0e2 at bd21202f1 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/228 on voc-lead's carry of the five (7.306.00 to 7.310.00) and its landing fixes (tree 447d95b6, at 1af767042): its file or one it imports changed (S12a-2a's 409 for a request naming no workspace, and the landing's suite fixes), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/231 on voc-lead's train (7.320.00 to 7.337.01 and its landing fixes, at 3a35cad73): a file it reads changed on the train, which moved its digest. The Break, Red and Green above are this run's, the break the earlier verdict's own, applied to the file as it is now.
- **Re-recorded** by voc-eval3/1: Re-recorded at train 7's frozen f7af9095d (voc-mp-g's S7 series, 7.351.00 to 7.359.00, and its landing fixes moved this test's digest): the verdict's own break replayed on today's code, red at its assertion, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 16's frozen sha (43aa2230c): the entry moved with the S7 stack's and the landing fixes' edits to its test file or the files it reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
