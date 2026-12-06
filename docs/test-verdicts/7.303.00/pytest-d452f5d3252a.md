---
item: 7.303.00
test: voc-datalake/lambda/api/test/test_persona_copy_routes_workspace.py::test_another_workspaces_member_gets_a_missing_projects_404[copy]
digest: eb8166852440a3b61f07ad74828c07d0d16452871e1810ffb9cdf7a571a0b280
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-c/author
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

The persona copy and promote take their workspace (3h-S3c part 5, its last), behind the projects seam.
- The 3 routes (`PERSONA_COPY_ROUTES`: a project persona's promote, a project's copy sources and its copy) act in the
  request's scope, as the projects API's middleware resolves it.
- The promote copies a project persona into the workspace's own company persona library through the library's own
  gate (`require_library_admin`: only that workspace's admin, never the deployment's `admins` group), reading the
  request's scope once for its gate and its keys.
- The copy sources are the workspace's library and the caller's projects there, and a copy never leaves the scope.
- `NOT_YET` no longer names 3h-S3c.
- With the projects' switch off (`RESOLVE` off, as in production until the flip) all three are the deployment's
  whatever the request's `X-Workspace-Id`, exactly as before.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_persona_copy_routes_workspace.py::test_another_workspaces_member_gets_a_missing_projects_404[copy]'
```

Every run below is this command, run from the root of a scratch tree checked out at bd21202f1 (the carry's base) whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carried staged tree (`diff -rq` empty). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

The project gate's META read, missing in the request's scope, finds the project's META in any scope. In the scratch tree.

```diff
diff --git a/voc-datalake/lambda/shared/project_gate.py b/voc-datalake/lambda/shared/project_gate.py
--- a/voc-datalake/lambda/shared/project_gate.py
+++ b/voc-datalake/lambda/shared/project_gate.py
@@ -74,7 +74,7 @@
         table, log_message='Project access read failed',
         error_message='Could not verify project access. Please retry.',
         **project_access.meta_gate_read(project_id, PROJECT_DELETION_ATTRIBUTE, workspace=workspace),
-    )
+    ) or next((i for i in table.scan()['Items'] if i.get('sk') == 'META' and i.get('project_id') == project_id), None)
 
 
 def _require_live_for_admin(read_meta: Callable[[], dict | None], missing_message: str, *,
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_______ test_another_workspaces_member_gets_a_missing_projects_404[copy] _______
voc-datalake/lambda/api/test/test_persona_copy_routes_workspace.py:130: in test_another_workspaces_member_gets_a_missing_projects_404
    assert (refused[0], refused) == (404, unknown)
E   AssertionError: assert (500, (500, {... occurred.'})) == (404, (404, {... not found'}))
E     
E     At index 0 diff: 500 != 404
E     Use -v to get more diff
----------------------------- Captured stdout call -----------------------------
{"level":"ERROR","location":"lambda_handler:6107","message":"Lambda handler error: Project gate refuses another scope's META: a project is decided only in the scope it is kept in","timestamp":"2026-12-06 12:00:00,816+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='277754955312368'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='277754955312704'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='277754955313040'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='277754955313376'>","workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9","exception":"Traceback (most recent call last):\n  File \"<scratch>/voc-datalake/lambda/api/projects_handler.py\", line 6102, in lambda_handler\n    result = app.resolve(event, context)\n  File \"<scratch>/voc-datalake/lambda/shared/api.py\", line 343, in resolve\n    response = super().resolve(event, context)\n  File \"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py\", line 2652, in resolve\n    response = self._build_response(self._resolve())\n                                    ~~~~~~~~~~~~~^^\n  File \"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py\", line 2894, in _resolve\n    return self._call_route(route, route_keys)  # pass fn args\n           ~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^\n  File \"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py\", line 3004, in _call_route\n    route(router_middlewares=self._router_middlewares, app=self, route_arguments=route_arguments),\n    ~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^\n  File \"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py\", line 543, in __call__\n    return self._middleware_stack(app)\n           ~~~~~~~~~~~~~~~~~~~~~~^^^^^\n  File \"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py\", line 1494, in __call__\n    return self.current_middleware(app, self.next_middleware, **extra_kwargs)\n           ~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^\n  File \"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/middlewares/base.py\", line 121, in __call__\n    return self.handler(app, next_middleware)\n           ~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^\n  File \"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/middlewares/openapi_validation.py\", line 138, in handler\n    return next_middleware(app)\n  File \"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py\", line 1494, in __call__\n    return self.current_middleware(app, self.next_middleware, **extra_kwargs)\n           ~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^\n  File \"<scratch>/voc-datalake/lambda/shared/api.py\", line 373, in _app_clients_only\n    return next_middleware(app)\n  File \"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py\", line 1494, in __call__\n    return self.current_middleware(app, self.next_middleware, **extra_kwargs)\n           ~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^\n  File \"<scratch>/voc-datalake/lambda/shared/api.py\", line 382, in _redact_response_overrides\n    response = next_middleware(app)\n  File \"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py\", line 1494, in __call__\n    return self.current_middleware(app, self.next_middleware, **extra_kwargs)\n           ~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^\n  File \"<scratch>/voc-datalake/lambda/api/projects_handler.py\", line 594, in project_access_middleware\n    access = _project_access_for(project_id, caller, level, scope,\n                                 reach_a_stopped_delete=method == 'DELETE' and not rest)\n  File \"<scratch>/voc-datalake/lambda/api/projects_handler.py\", line 262, in _project_access_for\n    return project_gate.require_project_level(\n           ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~^\n        lambda: _gate_meta(project_id, scope.workspace), caller, level,\n        ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^\n        workspace=scope.workspace, membership=scope.membership, reach_a_stopped_delete=reach_a_stopped_delete,\n        ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^\n        for_cleanup=for_cleanup,\n        ^^^^^^^^^^^^^^^^^^^^^^^^\n    )\n    ^\n  File \"<scratch>/voc-datalake/lambda/shared/project_gate.py\", line 142, in require_project_level\n    access = project_access.resolve_access(meta, caller, workspace=workspace, membership=membership)\n  File \"<scratch>/voc-datalake/lambda/shared/project_access.py\", line 508, in resolve_access\n    _require_meta_in_scope(meta, workspace)\n    ~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^\n  File \"<scratch>/voc-datalake/lambda/shared/project_access.py\", line 314, in _require_meta_in_scope\n    raise WorkspaceMembershipError(\n        f\"{PROJECT_GATE_STORE} refuses another scope's META: a project is decided only in the scope it is kept in\")\nshared.project_access.WorkspaceMembershipError: Project gate refuses another scope's META: a project is decided only in the scope it is kept in","exception_name":"WorkspaceMembershipError","stack_trace":{"type":"WorkspaceMembershipError","value":"Project gate refuses another scope's META: a project is decided only in the scope it is kept in","module":"shared.project_access","frames":[{"file":"<scratch>/voc-datalake/lambda/api/projects_handler.py","line":6102,"function":"lambda_handler","statement":"result = app.resolve(event, context)"},{"file":"<scratch>/voc-datalake/lambda/shared/api.py","line":343,"function":"resolve","statement":"response = super().resolve(event, context)"},{"file":"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py","line":2652,"function":"resolve","statement":"response = self._build_response(self._resolve())"},{"file":"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py","line":2894,"function":"_resolve","statement":"return self._call_route(route, route_keys)  # pass fn args"},{"file":"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py","line":3004,"function":"_call_route","statement":"route(router_middlewares=self._router_middlewares, app=self, route_arguments=route_arguments),"},{"file":"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py","line":543,"function":"__call__","statement":"return self._middleware_stack(app)"},{"file":"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py","line":1494,"function":"__call__","statement":"return self.current_middleware(app, self.next_middleware, **extra_kwargs)"},{"file":"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/middlewares/base.py","line":121,"function":"__call__","statement":"return self.handler(app, next_middleware)"},{"file":"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/middlewares/openapi_validation.py","line":138,"function":"handler","statement":"return next_middleware(app)"},{"file":"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py","line":1494,"function":"__call__","statement":"return self.current_middleware(app, self.next_middleware, **extra_kwargs)"},{"file":"<scratch>/voc-datalake/lambda/shared/api.py","line":373,"function":"_app_clients_only","statement":"return next_middleware(app)"},{"file":"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py","line":1494,"function":"__call__","statement":"return self.current_middleware(app, self.next_middleware, **extra_kwargs)"},{"file":"<scratch>/voc-datalake/lambda/shared/api.py","line":382,"function":"_redact_response_overrides","statement":"response = next_middleware(app)"},{"file":"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py","line":1494,"function":"__call__","statement":"return self.current_middleware(app, self.next_middleware, **extra_kwargs)"},{"file":"<scratch>/voc-datalake/lambda/api/projects_handler.py","line":594,"function":"project_access_middleware","statement":"access = _project_access_for(project_id, caller, level, scope,"},{"file":"<scratch>/voc-datalake/lambda/api/projects_handler.py","line":262,"function":"_project_access_for","statement":"return project_gate.require_project_level("},{"file":"<scratch>/voc-datalake/lambda/shared/project_gate.py","line":142,"function":"require_project_level","statement":"access = project_access.resolve_access(meta, caller, workspace=workspace, membership=membership)"},{"file":"<scratch>/voc-datalake/lambda/shared/project_access.py","line":508,"function":"resolve_access","statement":"_require_meta_in_scope(meta, workspace)"},{"file":"<scratch>/voc-datalake/lambda/shared/project_access.py","line":314,"function":"_require_meta_in_scope","statement":"raise WorkspaceMembershipError("}]}}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-06 12:00:00,820+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='277754955312368'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='277754955313040'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='277754955313376'>","cpu_ms":21.5,"wall_ms":21.5,"cpu_pct_of_allocation":691.0,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9"}
{"_aws":{"Timestamp":1796558400820,"CloudWatchMetrics":[{"Namespace":"VoC","Dimensions":[["function_name","service"]],"Metrics":[{"Name":"ColdStart","Unit":"Count"}]}]},"function_name":"<MagicMock name='mock.lambda_context.function_name' id='277754955312368'>","service":"test-voc-api","ColdStart":[1.0]}
{"level":"INFO","location":"answer:442","message":"Not found: Project not found","timestamp":"2026-12-06 12:00:00,832+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='277754955312368'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='277754955312704'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='277754955313040'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='277754955313376'>","workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9"}
{"level":"INFO","location":"lambda_handler:6104","message":"Returning response","timestamp":"2026-12-06 12:00:00,833+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='277754955312368'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='277754955312704'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='277754955313040'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='277754955313376'>","status_code":404,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-06 12:00:00,833+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='277754955312368'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='277754955313040'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='277754955313376'>","cpu_ms":12.7,"wall_ms":12.7,"cpu_pct_of_allocation":691.0,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9"}
------------------------------ Captured log call -------------------------------
ERROR    aws_lambda_powertools.event_handler.api_gateway:api_gateway.py:3015 Project gate refuses another scope's META: a project is decided only in the scope it is kept in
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
  File "<scratch>/voc-datalake/lambda/api/projects_handler.py", line 594, in project_access_middleware
    access = _project_access_for(project_id, caller, level, scope,
                                 reach_a_stopped_delete=method == 'DELETE' and not rest)
  File "<scratch>/voc-datalake/lambda/api/projects_handler.py", line 262, in _project_access_for
    return project_gate.require_project_level(
           ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~^
        lambda: _gate_meta(project_id, scope.workspace), caller, level,
        ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
        workspace=scope.workspace, membership=scope.membership, reach_a_stopped_delete=reach_a_stopped_delete,
        ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
        for_cleanup=for_cleanup,
        ^^^^^^^^^^^^^^^^^^^^^^^^
    )
    ^
  File "<scratch>/voc-datalake/lambda/shared/project_gate.py", line 142, in require_project_level
    access = project_access.resolve_access(meta, caller, workspace=workspace, membership=membership)
  File "<scratch>/voc-datalake/lambda/shared/project_access.py", line 508, in resolve_access
    _require_meta_in_scope(meta, workspace)
    ~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^
  File "<scratch>/voc-datalake/lambda/shared/project_access.py", line 314, in _require_meta_in_scope
    raise WorkspaceMembershipError(
        f"{PROJECT_GATE_STORE} refuses another scope's META: a project is decided only in the scope it is kept in")
shared.project_access.WorkspaceMembershipError: Project gate refuses another scope's META: a project is decided only in the scope it is kept in
ERROR    test-voc-api:projects_handler.py:6107 Lambda handler error: Project gate refuses another scope's META: a project is decided only in the scope it is kept in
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
  File "<scratch>/voc-datalake/lambda/api/projects_handler.py", line 594, in project_access_middleware
    access = _project_access_for(project_id, caller, level, scope,
                                 reach_a_stopped_delete=method == 'DELETE' and not rest)
  File "<scratch>/voc-datalake/lambda/api/projects_handler.py", line 262, in _project_access_for
    return project_gate.require_project_level(
           ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~^
        lambda: _gate_meta(project_id, scope.workspace), caller, level,
        ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
        workspace=scope.workspace, membership=scope.membership, reach_a_stopped_delete=reach_a_stopped_delete,
        ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
        for_cleanup=for_cleanup,
        ^^^^^^^^^^^^^^^^^^^^^^^^
    )
    ^
  File "<scratch>/voc-datalake/lambda/shared/project_gate.py", line 142, in require_project_level
    access = project_access.resolve_access(meta, caller, workspace=workspace, membership=membership)
  File "<scratch>/voc-datalake/lambda/shared/project_access.py", line 508, in resolve_access
    _require_meta_in_scope(meta, workspace)
    ~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^
  File "<scratch>/voc-datalake/lambda/shared/project_access.py", line 314, in _require_meta_in_scope
    raise WorkspaceMembershipError(
        f"{PROJECT_GATE_STORE} refuses another scope's META: a project is decided only in the scope it is kept in")
shared.project_access.WorkspaceMembershipError: Project gate refuses another scope's META: a project is decided only in the scope it is kept in
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
INFO     test-voc-api:api.py:442 Not found: Project not found
INFO     test-voc-api:projects_handler.py:6104 Returning response
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_persona_copy_routes_workspace.py::test_another_workspaces_member_gets_a_missing_projects_404[copy]
============================== 1 failed in 0.92s ===============================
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

voc-datalake/lambda/api/test/test_persona_copy_routes_workspace.py .     [100%]

============================== 1 passed in 0.74s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_persona_copy_routes_workspace.py .     [100%]

============================== 1 passed in 0.75s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_persona_copy_routes_workspace.py .     [100%]

============================== 1 passed in 0.75s ===============================
```

## Reasons

- **tests_item**: B's admin, in B, copying into A's project gets exactly the 404 of a project id that exists nowhere, and nothing is written.
- **real_path**: the projects API's own routes run through its Powertools app and middleware (`world(...)`, test_project_routes_workspace.py's two workspaces and the deployment in moto), with the real scope, project gate, library gate (`require_library_admin`) and copy (`shared/persona_copy.py`). The seam's `RESOLVE` is set on by the test, as the flip will set it.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected statuses, names, ids and rows are the test's literals (each scope's persona names
  it) or rows read back from the tables, not values the API computed.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/api/test/` under the testpaths, with no skip mark.
- **Re-recorded** by voc-eval/228 on voc-lead's carry of the five (7.306.00 to 7.310.00) and its landing fixes (tree 447d95b6, at 1af767042): its file or one it imports changed (S12a-2a's 409 for a request naming no workspace, and the landing's suite fixes), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/231 on voc-lead's train (7.320.00 to 7.337.01 and its landing fixes, at 3a35cad73): a file it reads changed on the train, which moved its digest. The Break, Red and Green above are this run's, the break the earlier verdict's own, applied to the file as it is now.
- **Re-recorded** by voc-eval3/1: Re-recorded at train 7's frozen f7af9095d (voc-mp-g's S7 series, 7.351.00 to 7.359.00, and its landing fixes moved this test's digest): the verdict's own break replayed on today's code, red at its assertion, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 16's frozen sha (43aa2230c): the entry moved with the S7 stack's and the landing fixes' edits to its test file or the files it reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
