---
item: 7.313.00
test: voc-datalake/lambda/api/test/test_design_objects_workspace.py::test_a_logo_another_scope_drafted_is_not_found_in_a_workspace
digest: b613184af95d71bd7f45efcfa6f1ee164ce9ef4f35a74a22f28e0b53ec853392
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-i/author
sha: 07e3d7e4e7f261809d503767955457a370dd4239
tree: 5f4804ab825faa83421cbbd97a6b4482f40a01e1
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Company context per workspace, part 2a: a workspace's design objects are its own, under ws/{ws}/company-context/design/ (no behaviour change with the projects' switch off).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_design_objects_workspace.py::test_a_logo_another_scope_drafted_is_not_found_in_a_workspace
```

## Break

In `voc-datalake/lambda/api/settings_handler.py`, `key = f'{design_assets.design_prefix(workspace)}{logo_id}' if isinstance(logo_id, str) else None; if key is None or company_logo.uploaded_logo_key(key, workspace) is None:` became `key = f'{design_assets.design_prefix(None)}{logo_id}' if isinstance(logo_id, str) else None  # voc-eval3 break: the deployment's logo, both walls; if key is None or company_logo.uploaded_logo_key(key, None) is None:`. In my scratch tree at train 28's frozen sha (f8fa1920e, voc-mp-work's HEAD with voc-lead's four landing fixes staged, tree b769940a); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/api/settings_handler.py b/voc-datalake/lambda/api/settings_handler.py
index 997b510db..e0ca0562c 100644
--- a/voc-datalake/lambda/api/settings_handler.py
+++ b/voc-datalake/lambda/api/settings_handler.py
@@ -1828,8 +1828,8 @@ def _drafted_logo_key(logo_id: object, workspace: WorkspaceScope | None) -> str
     """
     if logo_id in (None, ''):
         return None
-    key = f'{design_assets.design_prefix(workspace)}{logo_id}' if isinstance(logo_id, str) else None
-    if key is None or company_logo.uploaded_logo_key(key, workspace) is None:
+    key = f'{design_assets.design_prefix(None)}{logo_id}' if isinstance(logo_id, str) else None  # voc-eval3 break: the deployment's logo, both walls
+    if key is None or company_logo.uploaded_logo_key(key, None) is None:
         raise ValidationError('logo_id is not a logo from "Use this logo"')
     if not RAW_DATA_BUCKET or not _uploaded(key):
         raise ValidationError('logo_id: that logo file was not found; use the logo again')
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
________ test_a_logo_another_scope_drafted_is_not_found_in_a_workspace _________
voc-datalake/lambda/api/test/test_design_objects_workspace.py:129: in test_a_logo_another_scope_drafted_is_not_found_in_a_workspace
    assert theirs[0] == 400
E   assert 200 == 400
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-09 12:00:01,310+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='277784221617856'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='277784221619200'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='277784221619536'>","cpu_ms":362.3,"wall_ms":362.3,"cpu_pct_of_allocation":691.0,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"_aws":{"Timestamp":1796817601310,"CloudWatchMetrics":[{"Namespace":"VoC","Dimensions":[["function_name","service"]],"Metrics":[{"Name":"ColdStart","Unit":"Count"}]}]},"function_name":"<MagicMock name='mock.lambda_context.function_name' id='277784221617856'>","service":"test-voc-api","ColdStart":[1.0]}
{"level":"INFO","location":"answer:442","message":"Validation error: logo_id: that logo file was not found; use the logo again","timestamp":"2026-12-09 12:00:01,317+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='277784221617856'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='277784221618864'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='277784221619200'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='277784221619536'>","workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-09 12:00:01,318+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='277784221617856'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='277784221619200'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='277784221619536'>","cpu_ms":7.1,"wall_ms":7.1,"cpu_pct_of_allocation":690.9,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
------------------------------ Captured log call -------------------------------
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
ERROR    aws_lambda_powertools.tracing.tracer:tracer.py:720 Exception received from 'settings_handler.put_design_system_route' method
Traceback (most recent call last):
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/tracing/tracer.py", line 712, in decorate
    response = method(*args, **kwargs)
  File "<scratch>/voc-datalake/lambda/api/settings_handler.py", line 1804, in put_design_system_route
    drafted_logo = _drafted_logo_key(body.get('logo_id'), scope.workspace)
  File "<scratch>/voc-datalake/lambda/api/settings_handler.py", line 1831, in _drafted_logo_key
    raise ValidationError('logo_id: that logo file was not found; use the logo again')
shared.exceptions.ValidationError: logo_id: that logo file was not found; use the logo again
INFO     test-voc-api:api.py:442 Validation error: logo_id: that logo file was not found; use the logo again
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_design_objects_workspace.py::test_a_logo_another_scope_drafted_is_not_found_in_a_workspace
============================== 1 failed in 1.50s ===============================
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

voc-datalake/lambda/api/test/test_design_objects_workspace.py .          [100%]

============================== 1 passed in 0.92s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_design_objects_workspace.py .          [100%]

============================== 1 passed in 1.13s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_design_objects_workspace.py .          [100%]

============================== 1 passed in 0.90s ===============================
```

## Reasons

`test_a_logo_another_scope_drafted_is_not_found_in_a_workspace`: as its name says. Real path: the settings API's design routes (api/settings_handler.py) through the handler over moto's tables and bucket; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 07:0x and 10:2x (12-08) lines and voc-eval's B2a in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: train 32's frozen sha (07e3d7e4e, nothing staged): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 32's frozen sha (07e3d7e4e) with voc-lead's landing fixes staged (tree 5f4804ab): the entry moved with the staged test helper (cross_workspace_worlds.py, 04:44) its test loads The Break above is the recorded one, replayed; the Red and Green above are this run's.
