---
item: 7.313.00
test: voc-datalake/lambda/api/test/test_design_objects_workspace.py::test_a_logo_another_scope_drafted_is_not_found_in_a_workspace
digest: edcdcbc39569ad1eb7848bea55ee3c4d70ee59cd94fec0e4bf268ea27af1650b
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
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-11 12:00:01,169+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='257776699306544'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='257776699307888'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='257776699308224'>","cpu_ms":391.6,"wall_ms":391.8,"cpu_pct_of_allocation":690.8,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"_aws":{"Timestamp":1796990401170,"CloudWatchMetrics":[{"Namespace":"VoC","Dimensions":[["function_name","service"]],"Metrics":[{"Name":"ColdStart","Unit":"Count"}]}]},"function_name":"<MagicMock name='mock.lambda_context.function_name' id='257776699306544'>","service":"test-voc-api","ColdStart":[1.0]}
{"level":"INFO","location":"answer:486","message":"Validation error: logo_id: that logo file was not found; use the logo again","timestamp":"2026-12-11 12:00:01,176+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='257776699306544'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='257776699307552'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='257776699307888'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='257776699308224'>","workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-11 12:00:01,176+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='257776699306544'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='257776699307888'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='257776699308224'>","cpu_ms":6.5,"wall_ms":6.5,"cpu_pct_of_allocation":691.0,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
------------------------------ Captured log call -------------------------------
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
ERROR    aws_lambda_powertools.tracing.tracer:tracer.py:720 Exception received from 'settings_handler.put_design_system_route' method
Traceback (most recent call last):
    response = method(*args, **kwargs)
  File "<scratch>/voc-datalake/lambda/api/settings_handler.py", line 1811, in put_design_system_route
    drafted_logo = _drafted_logo_key(body.get('logo_id'), scope.workspace)
  File "<scratch>/voc-datalake/lambda/api/settings_handler.py", line 1838, in _drafted_logo_key
    raise ValidationError('logo_id: that logo file was not found; use the logo again')
shared.exceptions.ValidationError: logo_id: that logo file was not found; use the logo again
INFO     test-voc-api:api.py:486 Validation error: logo_id: that logo file was not found; use the logo again
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_design_objects_workspace.py::test_a_logo_another_scope_drafted_is_not_found_in_a_workspace
============================== 1 failed in 1.28s ===============================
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

============================== 1 passed in 0.88s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_design_objects_workspace.py .          [100%]

============================== 1 passed in 0.93s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_design_objects_workspace.py .          [100%]

============================== 1 passed in 0.87s ===============================
```

## Reasons

`test_a_logo_another_scope_drafted_is_not_found_in_a_workspace`: as its name says. Real path: the settings API's design routes (api/settings_handler.py) through the handler over moto's tables and bucket; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 07:0x and 10:2x (12-08) lines and voc-eval's B2a in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: train 32's frozen sha (07e3d7e4e, nothing staged): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 32's frozen sha (07e3d7e4e) with voc-lead's landing fixes staged (tree 5f4804ab): the entry moved with the staged test helper (cross_workspace_worlds.py, 04:44) its test loads The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 33's frozen sha (418943abe) with voc-lead's landing fix staged (tree 1dfa6384): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
