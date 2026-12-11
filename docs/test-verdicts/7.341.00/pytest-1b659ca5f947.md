---
item: 7.341.00
test: voc-datalake/lambda/design_capture/test_design_capture_worker.py::TestAWorkspacesWebsiteReference::test_a_workspace_that_is_not_active_is_never_captured
digest: 82a38411770f65a40791fd7a7a4e7cd34e5752a05ddda53217cfd879b633dde2
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-i/author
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

Company context per workspace, follow-ups 2, behind the projects' switch: the settings worker reads a workspace's design-tool tokens, strictly, only for a reference kind that uses them (Figma, GitHub), so an upload's refresh never fails on an unreadable token store; and no design worker (the settings worker's refresh, voc-design-capture's capture and its logo render) writes anything in a workspace that is not active: each checks the workspace's META status first, skips without a status check (fail closed), and fails on a status read that fails.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/design_capture/test_design_capture_worker.py::TestAWorkspacesWebsiteReference::test_a_workspace_that_is_not_active_is_never_captured
```

## Break

The capture's own check dropped (`… and False` on its `workspace_may_be_written` guard in `design_capture/capture_worker.py`). In my scratch tree at train 4's frozen sha (4346cfeed, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/design_capture/capture_worker.py b/voc-datalake/lambda/design_capture/capture_worker.py
index 173a52497..839c084ca 100644
--- a/voc-datalake/lambda/design_capture/capture_worker.py
+++ b/voc-datalake/lambda/design_capture/capture_worker.py
@@ -406,7 +406,7 @@ def run_capture(event: dict, deps: CaptureDeps) -> dict:
     except ValueError:
         logger.warning('Design capture skipped (the event names no valid workspace)')
         return {'status': 'skipped'}
-    if not workspace_may_be_written(workspace, deps.workspace_active):
+    if not workspace_may_be_written(workspace, deps.workspace_active) and False:
         logger.info('Design capture skipped (the workspace is not active)')
         return {'status': 'skipped'}
     item = _target(deps, event.get('ref_id'), workspace)
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_ TestAWorkspacesWebsiteReference.test_a_workspace_that_is_not_active_is_never_captured _
voc-datalake/lambda/design_capture/test_design_capture_worker.py:507: in test_a_workspace_that_is_not_active_is_never_captured
    assert (result, sessions) == ({'status': 'skipped'}, [])
E   AssertionError: assert ({'status': 'ready'}, [120]) == ({'status': 'skipped'}, [])
E     
E     At index 0 diff: {'status': 'ready'} != {'status': 'skipped'}
E     Use -v to get more diff
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"bedrock_call_with_retry:965","message":"[BEDROCK] Attempt 1/1 for step 'design_logo_pick'","timestamp":"2026-12-11 12:00:00,434+0000","service":"test-voc","workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"bedrock_call_with_retry:969","message":"[BEDROCK] Calling client.converse(logo pick) for step 'design_logo_pick'...","timestamp":"2026-12-11 12:00:00,435+0000","service":"test-voc","workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"WARNING","location":"choose_logo:134","message":"Logo pick call failed: NotImplementedError","timestamp":"2026-12-11 12:00:00,493+0000","service":"test-voc","workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"choose_logo:140","message":"Logo pick answer unusable; rules decide","timestamp":"2026-12-11 12:00:00,493+0000","service":"test-voc","workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"choose_logo:142","message":"Logo picked","timestamp":"2026-12-11 12:00:00,493+0000","service":"test-voc","by":"head_icon","fallback":"touch-icon","candidates":0,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"run_capture:432","message":"Design capture finished","timestamp":"2026-12-11 12:00:00,503+0000","service":"test-voc","status":"ready","ref_id":"ref_0123456789ab","host":"kirocrew.dev","workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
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
    return self._make_api_call(operation_name, kwargs)
           ~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^
  File "<scratch>/voc-datalake/lambda/shared/test/strict_iam.py", line 128, in judged_call
    return original(self, operation_name, api_params)
    return func(*args, **kwargs)
    http, parsed_response = self._make_request(
                            ~~~~~~~~~~~~~~~~~~^
        operation_model, request_dict, request_context
        ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
    )
    ^
    return self._endpoint.make_request(operation_model, request_dict)
           ~~~~~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
    return self._send_request(request_dict, operation_model)
           ~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
    raise exception
    responses = self._event_emitter.emit(event_name, request=request)
    return self._emitter.emit(aliased_event_name, **kwargs)
           ~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
    return self._emit(event_name, kwargs)
           ~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^
    response = handler(**kwargs)
    response = self.process_request(request)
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
    return cls()._dispatch(*args, **kwargs)
           ~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^
    return self.call_action()
           ~~~~~~~~~~~~~~~~^^
    raise NotImplementedError(f"The {action} action has not been implemented")
NotImplementedError: The converse action has not been implemented
ERROR    test-voc:converse.py:1020 [BEDROCK] Step 'design_logo_pick' failed after 1 attempts: The converse action has not been implemented
Traceback (most recent call last):
  File "<scratch>/voc-datalake/lambda/shared/converse.py", line 970, in bedrock_call_with_retry
    result = call()
  File "<scratch>/voc-datalake/lambda/shared/converse.py", line 470, in <lambda>
    lambda: client.converse(**kwargs),
            ~~~~~~~~~~~~~~~^^^^^^^^^^
    return self._make_api_call(operation_name, kwargs)
           ~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^
  File "<scratch>/voc-datalake/lambda/shared/test/strict_iam.py", line 128, in judged_call
    return original(self, operation_name, api_params)
    return func(*args, **kwargs)
    http, parsed_response = self._make_request(
                            ~~~~~~~~~~~~~~~~~~^
        operation_model, request_dict, request_context
        ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
    )
    ^
    return self._endpoint.make_request(operation_model, request_dict)
           ~~~~~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
    return self._send_request(request_dict, operation_model)
           ~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
    raise exception
    responses = self._event_emitter.emit(event_name, request=request)
    return self._emitter.emit(aliased_event_name, **kwargs)
           ~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
    return self._emit(event_name, kwargs)
           ~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^
    response = handler(**kwargs)
    response = self.process_request(request)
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
    return cls()._dispatch(*args, **kwargs)
           ~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^
    return self.call_action()
           ~~~~~~~~~~~~~~~~^^
    raise NotImplementedError(f"The {action} action has not been implemented")
NotImplementedError: The converse action has not been implemented
WARNING  test-voc:logo_pick.py:134 Logo pick call failed: NotImplementedError
INFO     test-voc:logo_pick.py:140 Logo pick answer unusable; rules decide
INFO     test-voc:logo_pick.py:142 Logo picked
INFO     test-voc:capture_worker.py:432 Design capture finished
=========================== short test summary info ============================
FAILED voc-datalake/lambda/design_capture/test_design_capture_worker.py::TestAWorkspacesWebsiteReference::test_a_workspace_that_is_not_active_is_never_captured
============================== 1 failed in 0.61s ===============================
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

============================== 1 passed in 0.49s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/design_capture/test_design_capture_worker.py .       [100%]

============================== 1 passed in 0.49s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/design_capture/test_design_capture_worker.py .       [100%]

============================== 1 passed in 0.50s ===============================
```

## Reasons

voc-design-capture's capture for a workspace that is not active opens no browser session and writes no object or row (the browser kit faked at its edge, the tables in moto). Red when the capture's check is dropped (and on D1).
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
