---
item: 7.322.00
test: voc-datalake/lambda/design_capture/test_design_capture_worker.py::TestAWorkspacesWebsiteReference::test_an_event_naming_a_workspace_never_captures_the_deployments_reference
digest: ab8ce0ed218466a87700e5e20abdaadf78fb83cc259281eb4cf80411c058c614
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-i/author
sha: 4346cfeeda48c35478e65ac259bfc09d0c5d05ab
tree: 4034be6836e93bdde0a79e1838789f149f58a2bf
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Company context per workspace, part 2b, its third slice, behind the projects' switch (`RESOLVE`): a workspace's website
references and its repository references' logo render, read, stored and recorded by voc-design-capture in the
workspace the event names.
- A workspace's website reference is added and refreshed there (nothing of the design system is refused in a
  workspace any more): its capture's event names the request's workspace (`workspace_payload`, from the resolved
  membership).
- The capture reads the reference in that scope only (another scope's id reads as none, and the event is skipped),
  stores its logo preview and icons under the workspace's `ws/{ws}/company-context/design/`, and records the outcome
  on the workspace's row. The repository logo's render event names the scope too, and the render reads, stores and
  writes there.
- A design worker's Bedrock calls and log lines are counted to the event's scope (`attributed_event_scope`; a
  malformed field: to no one).
- The capture role may put one workspace id's `logo_preview_*` and `icons_*`, and read and update its design-system
  partition (`StringLike`, one id in the pattern).
- With the switch off, the deployment's references, as before.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/design_capture/test_design_capture_worker.py::TestAWorkspacesWebsiteReference::test_an_event_naming_a_workspace_never_captures_the_deployments_reference
```

Every run below is this command, run from the root of a scratch tree checked out at c92ac348a (the author's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

The capture reads the reference in the deployment's scope whatever the event names. In the scratch tree:

```diff
diff --git a/voc-datalake/lambda/design_capture/capture_worker.py b/voc-datalake/lambda/design_capture/capture_worker.py
index 173a52497..a5c78ff8b 100644
--- a/voc-datalake/lambda/design_capture/capture_worker.py
+++ b/voc-datalake/lambda/design_capture/capture_worker.py
@@ -331,7 +331,7 @@ def with_page_logo(design: dict | None, logo: PageLogo) -> dict | None:
 
 def _target(deps: CaptureDeps, ref_id: object, workspace: WorkspaceScope | None) -> dict | None:
     """The website reference to capture, read in the scope the event names (another scope's id reads as none)."""
-    item = company_context.get_reference(deps.table, ref_id, workspace=workspace)
+    item = company_context.get_reference(deps.table, ref_id, workspace=None)
     if not item or item.get('kind') != 'website' or item.get('status') not in PROCESSABLE_STATUSES:
         return None
     return item
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_ TestAWorkspacesWebsiteReference.test_an_event_naming_a_workspace_never_captures_the_deployments_reference _
voc-datalake/lambda/design_capture/test_design_capture_worker.py:493: in test_an_event_naming_a_workspace_never_captures_the_deployments_reference
    assert result == {'status': 'skipped'}
E   AssertionError: assert {'status': 'ready'} == {'status': 'skipped'}
E     
E     Differing items:
E     {'status': 'ready'} != {'status': 'skipped'}
E     Use -v to get more diff
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"bedrock_call_with_retry:965","message":"[BEDROCK] Attempt 1/1 for step 'design_logo_pick'","timestamp":"2026-12-05 12:00:00,405+0000","service":"test-voc","workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"bedrock_call_with_retry:969","message":"[BEDROCK] Calling client.converse(logo pick) for step 'design_logo_pick'...","timestamp":"2026-12-05 12:00:00,405+0000","service":"test-voc","workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"ERROR","location":"bedrock_call_with_retry:1010","message":"[BEDROCK] Unexpected error for step 'design_logo_pick' after 0.05s: NotImplementedError: The converse action has not been implemented","timestamp":"2026-12-05 12:00:00,457+0000","service":"test-voc","workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8","exception":"Traceback (most recent call last):\n  File \"<scratch>/voc-datalake/lambda/shared/converse.py\", line 970, in bedrock_call_with_retry\n    result = call()\n  File \"<scratch>/voc-datalake/lambda/shared/converse.py\", line 470, in <lambda>\n    lambda: client.converse(**kwargs),\n            ~~~~~~~~~~~~~~~^^^^^^^^^^\n  File \"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/botocore/client.py\", line 606, in _api_call\n    return self._make_api_call(operation_name, kwargs)\n           ~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^\n  File \"<scratch>/voc-datalake/lambda/shared/test/strict_iam.py\", line 128, in judged_call\n    return original(self, operation_name, api_params)\n  File \"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/botocore/context.py\", line 123, in wrapper\n    return func(*args, **kwargs)\n  File \"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/botocore/client.py\", line 1076, in _make_api_call\n    http, parsed_response = self._make_request(\n                            ~~~~~~~~~~~~~~~~~~^\n        operation_model, request_dict, request_context\n        ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^\n    )\n    ^\n  File \"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/botocore/client.py\", line 1100, in _make_request\n    return self._endpoint.make_request(operation_model, request_dict)\n           ~~~~~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^\n  File \"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/botocore/endpoint.py\", line 119, in make_request\n    return self._send_request(request_dict, operation_model)\n           ~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^\n  File \"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/botocore/endpoint.py\", line 231, in _send_request\n    raise exception\n  File \"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/botocore/endpoint.py\", line 278, in _do_get_response\n    responses = self._event_emitter.emit(event_name, request=request)\n  File \"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/botocore/hooks.py\", line 412, in emit\n    return self._emitter.emit(aliased_event_name, **kwargs)\n           ~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^\n  File \"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/botocore/hooks.py\", line 256, in emit\n    return self._emit(event_name, kwargs)\n           ~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^\n  File \"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/botocore/hooks.py\", line 239, in _emit\n    response = handler(**kwargs)\n  File \"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/moto/core/botocore_stubber.py\", line 40, in __call__\n    response = self.process_request(request)\n  File \"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/moto/core/botocore_stubber.py\", line 110, in process_request\n    status, headers, body = method_to_execute(\n                            ~~~~~~~~~~~~~~~~~^\n        normalized_request,\n        ^^^^^^^^^^^^^^^^^^^\n        normalized_request.raw_url,\n        ^^^^^^^^^^^^^^^^^^^^^^^^^^^\n        normalized_request.headers,\n        ^^^^^^^^^^^^^^^^^^^^^^^^^^^\n    )\n    ^\n  File \"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/moto/core/responses.py\", line 218, in dispatch\n    return cls()._dispatch(*args, **kwargs)\n           ~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^\n  File \"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/moto/core/responses.py\", line 399, in _dispatch\n    return self.call_action()\n           ~~~~~~~~~~~~~~~~^^\n  File \"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/moto/core/responses.py\", line 504, in call_action\n    raise NotImplementedError(f\"The {action} action has not been implemented\")\nNotImplementedError: The converse action has not been implemented","exception_name":"NotImplementedError","stack_trace":{"type":"NotImplementedError","value":"The converse action has not been implemented","module":"builtins","frames":[{"file":"<scratch>/voc-datalake/lambda/shared/converse.py","line":970,"function":"bedrock_call_with_retry","statement":"result = call()"},{"file":"<scratch>/voc-datalake/lambda/shared/converse.py","line":470,"function":"<lambda>","statement":"lambda: client.converse(**kwargs),"},{"file":"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/botocore/client.py","line":606,"function":"_api_call","statement":"return self._make_api_call(operation_name, kwargs)"},{"file":"<scratch>/voc-datalake/lambda/shared/test/strict_iam.py","line":128,"function":"judged_call","statement":"return original(self, operation_name, api_params)"},{"file":"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/botocore/context.py","line":123,"function":"wrapper","statement":"return func(*args, **kwargs)"},{"file":"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/botocore/client.py","line":1076,"function":"_make_api_call","statement":"http, parsed_response = self._make_request("},{"file":"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/botocore/client.py","line":1100,"function":"_make_request","statement":"return self._endpoint.make_request(operation_model, request_dict)"},{"file":"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/botocore/endpoint.py","line":119,"function":"make_request","statement":"return self._send_request(request_dict, operation_model)"},{"file":"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/botocore/endpoint.py","line":231,"function":"_send_request","statement":"raise exception"},{"file":"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/botocore/endpoint.py","line":278,"function":"_do_get_response","statement":"responses = self._event_emitter.emit(event_name, request=request)"},{"file":"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/botocore/hooks.py","line":412,"function":"emit","statement":"return self._emitter.emit(aliased_event_name, **kwargs)"},{"file":"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/botocore/hooks.py","line":256,"function":"emit","statement":"return self._emit(event_name, kwargs)"},{"file":"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/botocore/hooks.py","line":239,"function":"_emit","statement":"response = handler(**kwargs)"},{"file":"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/moto/core/botocore_stubber.py","line":40,"function":"__call__","statement":"response = self.process_request(request)"},{"file":"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/moto/core/botocore_stubber.py","line":110,"function":"process_request","statement":"status, headers, body = method_to_execute("},{"file":"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/moto/core/responses.py","line":218,"function":"dispatch","statement":"return cls()._dispatch(*args, **kwargs)"},{"file":"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/moto/core/responses.py","line":399,"function":"_dispatch","statement":"return self.call_action()"},{"file":"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/moto/core/responses.py","line":504,"function":"call_action","statement":"raise NotImplementedError(f\"The {action} action has not been implemented\")"}]}}
{"level":"ERROR","location":"bedrock_call_with_retry:1020","message":"[BEDROCK] Step 'design_logo_pick' failed after 1 attempts: The converse action has not been implemented","timestamp":"2026-12-05 12:00:00,460+0000","service":"test-voc","workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8","exception":"Traceback (most recent call last):\n  File \"<scratch>/voc-datalake/lambda/shared/converse.py\", line 970, in bedrock_call_with_retry\n    result = call()\n  File \"<scratch>/voc-datalake/lambda/shared/converse.py\", line 470, in <lambda>\n    lambda: client.converse(**kwargs),\n            ~~~~~~~~~~~~~~~^^^^^^^^^^\n  File \"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/botocore/client.py\", line 606, in _api_call\n    return self._make_api_call(operation_name, kwargs)\n           ~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^\n  File \"<scratch>/voc-datalake/lambda/shared/test/strict_iam.py\", line 128, in judged_call\n    return original(self, operation_name, api_params)\n  File \"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/botocore/context.py\", line 123, in wrapper\n    return func(*args, **kwargs)\n  File \"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/botocore/client.py\", line 1076, in _make_api_call\n    http, parsed_response = self._make_request(\n                            ~~~~~~~~~~~~~~~~~~^\n        operation_model, request_dict, request_context\n        ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^\n    )\n    ^\n  File \"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/botocore/client.py\", line 1100, in _make_request\n    return self._endpoint.make_request(operation_model, request_dict)\n           ~~~~~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^\n  File \"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/botocore/endpoint.py\", line 119, in make_request\n    return self._send_request(request_dict, operation_model)\n           ~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^\n  File \"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/botocore/endpoint.py\", line 231, in _send_request\n    raise exception\n  File \"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/botocore/endpoint.py\", line 278, in _do_get_response\n    responses = self._event_emitter.emit(event_name, request=request)\n  File \"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/botocore/hooks.py\", line 412, in emit\n    return self._emitter.emit(aliased_event_name, **kwargs)\n           ~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^\n  File \"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/botocore/hooks.py\", line 256, in emit\n    return self._emit(event_name, kwargs)\n           ~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^\n  File \"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/botocore/hooks.py\", line 239, in _emit\n    response = handler(**kwargs)\n  File \"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/moto/core/botocore_stubber.py\", line 40, in __call__\n    response = self.process_request(request)\n  File \"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/moto/core/botocore_stubber.py\", line 110, in process_request\n    status, headers, body = method_to_execute(\n                            ~~~~~~~~~~~~~~~~~^\n        normalized_request,\n        ^^^^^^^^^^^^^^^^^^^\n        normalized_request.raw_url,\n        ^^^^^^^^^^^^^^^^^^^^^^^^^^^\n        normalized_request.headers,\n        ^^^^^^^^^^^^^^^^^^^^^^^^^^^\n    )\n    ^\n  File \"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/moto/core/responses.py\", line 218, in dispatch\n    return cls()._dispatch(*args, **kwargs)\n           ~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^\n  File \"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/moto/core/responses.py\", line 399, in _dispatch\n    return self.call_action()\n           ~~~~~~~~~~~~~~~~^^\n  File \"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/moto/core/responses.py\", line 504, in call_action\n    raise NotImplementedError(f\"The {action} action has not been implemented\")\nNotImplementedError: The converse action has not been implemented","exception_name":"NotImplementedError","stack_trace":{"type":"NotImplementedError","value":"The converse action has not been implemented","module":"builtins","frames":[{"file":"<scratch>/voc-datalake/lambda/shared/converse.py","line":970,"function":"bedrock_call_with_retry","statement":"result = call()"},{"file":"<scratch>/voc-datalake/lambda/shared/converse.py","line":470,"function":"<lambda>","statement":"lambda: client.converse(**kwargs),"},{"file":"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/botocore/client.py","line":606,"function":"_api_call","statement":"return self._make_api_call(operation_name, kwargs)"},{"file":"<scratch>/voc-datalake/lambda/shared/test/strict_iam.py","line":128,"function":"judged_call","statement":"return original(self, operation_name, api_params)"},{"file":"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/botocore/context.py","line":123,"function":"wrapper","statement":"return func(*args, **kwargs)"},{"file":"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/botocore/client.py","line":1076,"function":"_make_api_call","statement":"http, parsed_response = self._make_request("},{"file":"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/botocore/client.py","line":1100,"function":"_make_request","statement":"return self._endpoint.make_request(operation_model, request_dict)"},{"file":"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/botocore/endpoint.py","line":119,"function":"make_request","statement":"return self._send_request(request_dict, operation_model)"},{"file":"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/botocore/endpoint.py","line":231,"function":"_send_request","statement":"raise exception"},{"file":"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/botocore/endpoint.py","line":278,"function":"_do_get_response","statement":"responses = self._event_emitter.emit(event_name, request=request)"},{"file":"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/botocore/hooks.py","line":412,"function":"emit","statement":"return self._emitter.emit(aliased_event_name, **kwargs)"},{"file":"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/botocore/hooks.py","line":256,"function":"emit","statement":"return self._emit(event_name, kwargs)"},{"file":"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/botocore/hooks.py","line":239,"function":"_emit","statement":"response = handler(**kwargs)"},{"file":"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/moto/core/botocore_stubber.py","line":40,"function":"__call__","statement":"response = self.process_request(request)"},{"file":"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/moto/core/botocore_stubber.py","line":110,"function":"process_request","statement":"status, headers, body = method_to_execute("},{"file":"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/moto/core/responses.py","line":218,"function":"dispatch","statement":"return cls()._dispatch(*args, **kwargs)"},{"file":"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/moto/core/responses.py","line":399,"function":"_dispatch","statement":"return self.call_action()"},{"file":"<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/moto/core/responses.py","line":504,"function":"call_action","statement":"raise NotImplementedError(f\"The {action} action has not been implemented\")"}]}}
{"level":"WARNING","location":"choose_logo:134","message":"Logo pick call failed: NotImplementedError","timestamp":"2026-12-05 12:00:00,463+0000","service":"test-voc","workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"choose_logo:140","message":"Logo pick answer unusable; rules decide","timestamp":"2026-12-05 12:00:00,463+0000","service":"test-voc","workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"choose_logo:142","message":"Logo picked","timestamp":"2026-12-05 12:00:00,463+0000","service":"test-voc","by":"head_icon","fallback":"touch-icon","candidates":0,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"record_outcome:809","message":"Design reference archived or removed before its refresh finished; outcome dropped","timestamp":"2026-12-05 12:00:00,472+0000","service":"test-voc","workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"run_capture:432","message":"Design capture finished","timestamp":"2026-12-05 12:00:00,472+0000","service":"test-voc","status":"ready","ref_id":"ref_0123456789ab","host":"kirocrew.dev","workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
------------------------------ Captured log call -------------------------------
INFO     test-voc:converse.py:965 [BEDROCK] Attempt 1/1 for step 'design_logo_pick'
INFO     test-voc:converse.py:969 [BEDROCK] Calling client.converse(logo pick) for step 'design_logo_pick'...
ERROR    test-voc:converse.py:1010 [BEDROCK] Unexpected error for step 'design_logo_pick' after 0.05s: NotImplementedError: The converse action has not been implemented
Traceback (most recent call last):
  File "<scratch>/voc-datalake/lambda/shared/converse.py", line 970, in bedrock_call_with_retry
    result = call()
  File "<scratch>/voc-datalake/lambda/shared/converse.py", line 470, in <lambda>
    lambda: client.converse(**kwargs),
            ~~~~~~~~~~~~~~~^^^^^^^^^^
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/botocore/client.py", line 606, in _api_call
    return self._make_api_call(operation_name, kwargs)
           ~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^
  File "<scratch>/voc-datalake/lambda/shared/test/strict_iam.py", line 128, in judged_call
    return original(self, operation_name, api_params)
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/botocore/context.py", line 123, in wrapper
    return func(*args, **kwargs)
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/botocore/client.py", line 1076, in _make_api_call
    http, parsed_response = self._make_request(
                            ~~~~~~~~~~~~~~~~~~^
        operation_model, request_dict, request_context
        ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
    )
    ^
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/botocore/client.py", line 1100, in _make_request
    return self._endpoint.make_request(operation_model, request_dict)
           ~~~~~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/botocore/endpoint.py", line 119, in make_request
    return self._send_request(request_dict, operation_model)
           ~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/botocore/endpoint.py", line 231, in _send_request
    raise exception
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/botocore/endpoint.py", line 278, in _do_get_response
    responses = self._event_emitter.emit(event_name, request=request)
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/botocore/hooks.py", line 412, in emit
    return self._emitter.emit(aliased_event_name, **kwargs)
           ~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/botocore/hooks.py", line 256, in emit
    return self._emit(event_name, kwargs)
           ~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/botocore/hooks.py", line 239, in _emit
    response = handler(**kwargs)
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/moto/core/botocore_stubber.py", line 40, in __call__
    response = self.process_request(request)
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/moto/core/botocore_stubber.py", line 110, in process_request
    status, headers, body = method_to_execute(
                            ~~~~~~~~~~~~~~~~~^
        normalized_request,
        ^^^^^^^^^^^^^^^^^^^
        normalized_request.raw_url,
        ^^^^^^^^^^^^^^^^^^^^^^^^^^^
        normalized_request.headers,
        ^^^^^^^^^^^^^^^^^^^^^^^^^^^
    )
    ^
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/moto/core/responses.py", line 218, in dispatch
    return cls()._dispatch(*args, **kwargs)
           ~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/moto/core/responses.py", line 399, in _dispatch
    return self.call_action()
           ~~~~~~~~~~~~~~~~^^
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/moto/core/responses.py", line 504, in call_action
    raise NotImplementedError(f"The {action} action has not been implemented")
NotImplementedError: The converse action has not been implemented
ERROR    test-voc:converse.py:1020 [BEDROCK] Step 'design_logo_pick' failed after 1 attempts: The converse action has not been implemented
Traceback (most recent call last):
  File "<scratch>/voc-datalake/lambda/shared/converse.py", line 970, in bedrock_call_with_retry
    result = call()
  File "<scratch>/voc-datalake/lambda/shared/converse.py", line 470, in <lambda>
    lambda: client.converse(**kwargs),
            ~~~~~~~~~~~~~~~^^^^^^^^^^
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/botocore/client.py", line 606, in _api_call
    return self._make_api_call(operation_name, kwargs)
           ~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^
  File "<scratch>/voc-datalake/lambda/shared/test/strict_iam.py", line 128, in judged_call
    return original(self, operation_name, api_params)
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/botocore/context.py", line 123, in wrapper
    return func(*args, **kwargs)
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/botocore/client.py", line 1076, in _make_api_call
    http, parsed_response = self._make_request(
                            ~~~~~~~~~~~~~~~~~~^
        operation_model, request_dict, request_context
        ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
    )
    ^
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/botocore/client.py", line 1100, in _make_request
    return self._endpoint.make_request(operation_model, request_dict)
           ~~~~~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/botocore/endpoint.py", line 119, in make_request
    return self._send_request(request_dict, operation_model)
           ~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/botocore/endpoint.py", line 231, in _send_request
    raise exception
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/botocore/endpoint.py", line 278, in _do_get_response
    responses = self._event_emitter.emit(event_name, request=request)
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/botocore/hooks.py", line 412, in emit
    return self._emitter.emit(aliased_event_name, **kwargs)
           ~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/botocore/hooks.py", line 256, in emit
    return self._emit(event_name, kwargs)
           ~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/botocore/hooks.py", line 239, in _emit
    response = handler(**kwargs)
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/moto/core/botocore_stubber.py", line 40, in __call__
    response = self.process_request(request)
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/moto/core/botocore_stubber.py", line 110, in process_request
    status, headers, body = method_to_execute(
                            ~~~~~~~~~~~~~~~~~^
        normalized_request,
        ^^^^^^^^^^^^^^^^^^^
        normalized_request.raw_url,
        ^^^^^^^^^^^^^^^^^^^^^^^^^^^
        normalized_request.headers,
        ^^^^^^^^^^^^^^^^^^^^^^^^^^^
    )
    ^
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/moto/core/responses.py", line 218, in dispatch
    return cls()._dispatch(*args, **kwargs)
           ~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/moto/core/responses.py", line 399, in _dispatch
    return self.call_action()
           ~~~~~~~~~~~~~~~~^^
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/moto/core/responses.py", line 504, in call_action
    raise NotImplementedError(f"The {action} action has not been implemented")
NotImplementedError: The converse action has not been implemented
WARNING  test-voc:logo_pick.py:134 Logo pick call failed: NotImplementedError
INFO     test-voc:logo_pick.py:140 Logo pick answer unusable; rules decide
INFO     test-voc:logo_pick.py:142 Logo picked
INFO     test-voc:design_references.py:809 Design reference archived or removed before its refresh finished; outcome dropped
INFO     test-voc:capture_worker.py:432 Design capture finished
=========================== short test summary info ============================
FAILED voc-datalake/lambda/design_capture/test_design_capture_worker.py::TestAWorkspacesWebsiteReference::test_an_event_naming_a_workspace_never_captures_the_deployments_reference
============================== 1 failed in 0.57s ===============================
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

voc-datalake/lambda/design_capture/test_design_capture_worker.py .       [100%]

============================== 1 passed in 0.45s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/design_capture/test_design_capture_worker.py .       [100%]

============================== 1 passed in 0.45s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/design_capture/test_design_capture_worker.py .       [100%]

============================== 1 passed in 0.46s ===============================
```

## Reasons

- **tests_item**: an event naming W for an id only the deployment has is skipped: the deployment's reference stays pending and no object is written.
- **real_path**: voc-design-capture's own `run_capture` with its `CaptureDeps` (a fake browser kit and image summariser, the settings table and the raw bucket in moto), so its own target read, logo and icon stores and outcome record run in the scope the event names.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected statuses, keys and prefixes are the test's literals or rows and objects read back from moto, not values the worker computed.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto and fakes, in process).
- **runs_in_gate**: a `test_` method of a `Test` class in `lambda/design_capture/` under the testpaths, with no skip mark.
- **Re-recorded** by voc-eval3/1: on train 4 (4346cfeed): 7.341.00 (voc-mp-i's follow-ups 2) changed this test's file (its cases, helpers and two fixed tests), so its digest moved; its assertions are unchanged. 7.341.00 rewrote the code around the recorded break, so the same change was made again on today's code; the diff above is that one. The Break above is the recorded one, replayed; the Red and Green above are this run's.
