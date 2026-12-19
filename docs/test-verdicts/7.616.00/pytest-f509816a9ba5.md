---
item: 7.616.00
test: voc-datalake/lambda/api/test/test_agents_engineering_judgement_fable.py::test_a_body_off_its_shape_is_a_400_and_changes_nothing[none]
digest: 507abf4268bc4e186bd918a348b40181ade52e8c63817c0225b2f39d4a704cc3
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g/author
sha: e25cf614918ad899bc071cee3ad20432c762d71a
tree: c3c8540fc1306be5483958bff5eed7c0f6b85998
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A deployment administrator can run the six judgement seats on Fable 5.2, off by default and only where the account's retention allows it; native Fable's follow-ups: the run and start dialogs grey Fab…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_agents_engineering_judgement_fable.py::test_a_body_off_its_shape_is_a_400_and_changes_nothing[none]'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (e25cf6149 with 7.616.00 applied, unstaged) at e25cf614918ad899bc071cee3ad20432c762d71a (tree c3c8540f), the gate's own pinned command. The author's tree was not edited.

## Break

An empty body passes the shape check. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/agents_engineering_judgement_routes.py
+++ b/voc-datalake/lambda/shared/agents_engineering_judgement_routes.py
@@ -85,1 +85,1 @@
-    if set(body) != {'on'} or not isinstance(body['on'], bool):
+    if 'on' in body and not isinstance(body['on'], bool):
```

## Red

```
_________ test_a_body_off_its_shape_is_a_400_and_changes_nothing[none] _________
<scratch>/voc-datalake/lambda/api/test/test_agents_engineering_judgement_fable.py:139: in test_a_body_off_its_shape_is_a_400_and_changes_nothing
    status, _answer = _call(lambda_context, 'PUT', ROUTE, body=body)
                      ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
<scratch>/voc-datalake/lambda/api/test/agents_handler_fixtures.py:80: in call
    response = agents_handler.lambda_handler(event(method, path, **kwargs), lambda_context)
               ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
<scratch>/voc-datalake/lambda/shared/e2e_tag.py:85: in wrapper
    return func(event, context)
           ^^^^^^^^^^^^^^^^^^^^
<venv>/lib/python3.15/site-packages/aws_lambda_powertools/logging/logger.py:554: in decorate
    return lambda_handler(event, context, *args, **kwargs)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
<venv>/lib/python3.15/site-packages/aws_lambda_powertools/tracing/tracer.py:351: in decorate
    response = lambda_handler(event, context, **kwargs)
               ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
<venv>/lib/python3.15/site-packages/aws_lambda_powertools/metrics/provider/base.py:208: in decorate
    response = lambda_handler(event, context, *args, **kwargs)
               ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
<scratch>/voc-datalake/lambda/shared/invocation_cost.py:89: in wrapper
    return func(event, context)
           ^^^^^^^^^^^^^^^^^^^^
<scratch>/voc-datalake/lambda/shared/model_profile.py:142: in wrapper
    return func(event, context)
           ^^^^^^^^^^^^^^^^^^^^
<scratch>/voc-datalake/lambda/api/agents_handler.py:3158: in lambda_handler
    return app.resolve(event, context)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^
<scratch>/voc-datalake/lambda/shared/api.py:346: in resolve
    response = super().resolve(event, context)
               ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
<venv>/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py:2667: in resolve
    response = self._build_response(self._resolve())
                                    ^^^^^^^^^^^^^^^
<venv>/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py:2909: in _resolve
    return self._call_route(route, route_keys)  # pass fn args
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
<venv>/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py:3019: in _call_route
    route(router_middlewares=self._router_middlewares, app=self, route_arguments=route_arguments),
    ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
<venv>/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py:543: in __call__
    return self._middleware_stack(app)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^
<venv>/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py:1509: in __call__
    return self.current_middleware(app, self.next_middleware, **extra_kwargs)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
<venv>/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/middlewares/base.py:121: in __call__
    return self.handler(app, next_middleware)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
<venv>/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/middlewares/openapi_validation.py:138: in handler
    return next_middleware(app)
           ^^^^^^^^^^^^^^^^^^^^
<venv>/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py:1509: in __call__
    return self.current_middleware(app, self.next_middleware, **extra_kwargs)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
<scratch>/voc-datalake/lambda/shared/api.py:376: in _app_clients_only
    return next_middleware(app)
           ^^^^^^^^^^^^^^^^^^^^
<venv>/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py:1509: in __call__
    return self.current_middleware(app, self.next_middleware, **extra_kwargs)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
<scratch>/voc-datalake/lambda/shared/api.py:422: in _refuse_deployment_writes_while_frozen
    return next_middleware(app)
           ^^^^^^^^^^^^^^^^^^^^
<venv>/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py:1509: in __call__
    return self.current_middleware(app, self.next_middleware, **extra_kwargs)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
<scratch>/voc-datalake/lambda/shared/api.py:434: in _redact_response_overrides
    response = next_middleware(app)
               ^^^^^^^^^^^^^^^^^^^^
<venv>/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py:1509: in __call__
    return self.current_middleware(app, self.next_middleware, **extra_kwargs)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
<scratch>/voc-datalake/lambda/shared/engineering_workspace.py:56: in refuse_engineering_not_moved
    return next_middleware(app)
           ^^^^^^^^^^^^^^^^^^^^
<venv>/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py:1509: in __call__
    return self.current_middleware(app, self.next_middleware, **extra_kwargs)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
<venv>/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/middlewares/base.py:121: in __call__
    return self.handler(app, next_middleware)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
<venv>/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/middlewares/openapi_validation.py:299: in handler
    response = next_middleware(app)
               ^^^^^^^^^^^^^^^^^^^^
<venv>/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py:1509: in __call__
    return self.current_middleware(app, self.next_middleware, **extra_kwargs)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
<venv>/lib/python3.15/site-packages/aws_lambda_powertools/event_handler/api_gateway.py:1639: in _registered_api_adapter
    return app._to_response(next_middleware(**route_args))
                            ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
<venv>/lib/python3.15/site-packages/aws_lambda_powertools/tracing/tracer.py:712: in decorate
    response = method(*args, **kwargs)
               ^^^^^^^^^^^^^^^^^^^^^^^
<scratch>/voc-datalake/lambda/shared/agents_engineering_judgement_routes.py:88: in put_judgement_fable
    kind = 'judgement_fable.on' if body['on'] else 'judgement_fable.off'
                                   ^^^^^^^^^^
E   KeyError: 'on'
FAILED <scratch>/voc-datalake/lambda/api/test/test_agents_engineering_judgement_fable.py::test_a_body_off_its_shape_is_a_400_and_changes_nothing[none]
============================== 1 failed in 2.08s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_agents_engineering_judgement_fable.py::test_a_body_off_its_shape_is_a_400_and_changes_nothing[none]
============================== 1 passed in 1.96s ===============================
```

```
============================== 1 passed in 1.95s ===============================
```

```
============================== 1 passed in 1.94s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.616.00 (Fable for the judgement seats; a workspace's every counter swept at its delete)'s rules, the one the break above breaks (an empty body passes the shape check).
- **real_path**: it drives the product's own code (agents_engineering_judgement_routes.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree c3c8540f at e25cf614918ad899bc071cee3ad20432c762d71a (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
