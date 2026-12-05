---
item: 7.313.00
test: voc-datalake/lambda/api/test/test_design_objects_workspace.py::test_a_logo_another_scope_drafted_is_not_found_in_a_workspace
digest: 7a7ea5c4209288b001bd3fc0f522c27334846beb325b2be453e9bdecefc8eb2c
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

Company context per workspace, part 2a, behind the projects seam: a workspace's design objects are its own, under
`ws/{ws}/company-context/design/`.
- The logo upload, a drafted logo, "Use this logo", and an upload or GitHub reference's create, refresh, archive and
  apply act in the request's workspace. Every key is built from the resolved scope; another scope's id or key gets the
  404 of one that exists nowhere, and is never signed or copied.
- The settings worker runs in the workspace its event names, never with the deployment's design-tool tokens or the
  browser render. A workspace's archive drops its copies' keys and keeps the objects until its hard delete.
- Memory's objective alignment reads the workspace's own company objectives with the switch on.
- The design-tool tokens and website and Figma references stay refused by name (409) in a workspace until part 2b.
- With the seam off (`RESOLVE` off, as in production until the flip) every route is the deployment's, as before.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_design_objects_workspace.py::test_a_logo_another_scope_drafted_is_not_found_in_a_workspace
```

Every run below is this command, run from the root of a scratch tree checked out at f55325f6b (the carry's base) whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carried staged tree (`diff -rq` empty). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

A drafted logo id is looked up under the deployment's prefix whatever the request's scope. In the scratch tree:

```diff
diff --git a/voc-datalake/lambda/api/settings_handler.py b/voc-datalake/lambda/api/settings_handler.py
index d103004dd..dc360005e 100644
--- a/voc-datalake/lambda/api/settings_handler.py
+++ b/voc-datalake/lambda/api/settings_handler.py
@@ -1831,7 +1831,7 @@ def _drafted_logo_key(logo_id: object, workspace: WorkspaceScope | None) -> str
         return None
     if not isinstance(logo_id, str) or not DRAFT_LOGO_ID_RE.fullmatch(logo_id):
         raise ValidationError('logo_id is not a logo from "Use this logo"')
-    key = f'{design_assets.design_prefix(workspace)}{logo_id}'
+    key = f'{design_assets.design_prefix(None)}{logo_id}'
     if not RAW_DATA_BUCKET or not _uploaded(key):
         raise ValidationError('logo_id: that logo file was not found; use the logo again')
     return key
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
________ test_a_logo_another_scope_drafted_is_not_found_in_a_workspace _________
voc-datalake/lambda/api/test/test_design_objects_workspace.py:129: in test_a_logo_another_scope_drafted_is_not_found_in_a_workspace
    assert theirs[0] == 400
E   assert 200 == 400
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-05 12:00:01,034+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='248436416722128'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='248436416723472'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='248436416723808'>","cpu_ms":328.6,"wall_ms":328.6,"cpu_pct_of_allocation":691.0,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"_aws":{"Timestamp":1796472001035,"CloudWatchMetrics":[{"Namespace":"VoC","Dimensions":[["function_name","service"]],"Metrics":[{"Name":"ColdStart","Unit":"Count"}]}]},"function_name":"<MagicMock name='mock.lambda_context.function_name' id='248436416722128'>","service":"test-voc-api","ColdStart":[1.0]}
{"level":"INFO","location":"answer:442","message":"Validation error: logo_id: that logo file was not found; use the logo again","timestamp":"2026-12-05 12:00:01,040+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='248436416722128'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='248436416723136'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='248436416723472'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='248436416723808'>","workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-05 12:00:01,041+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='248436416722128'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='248436416723472'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='248436416723808'>","cpu_ms":5.9,"wall_ms":5.9,"cpu_pct_of_allocation":690.9,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
------------------------------ Captured log call -------------------------------
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
ERROR    aws_lambda_powertools.tracing.tracer:tracer.py:720 Exception received from 'settings_handler.put_design_system_route' method
Traceback (most recent call last):
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/tracing/tracer.py", line 712, in decorate
    response = method(*args, **kwargs)
  File "<scratch>/voc-datalake/lambda/api/settings_handler.py", line 1810, in put_design_system_route
    drafted_logo = _drafted_logo_key(body.get('logo_id'), scope.workspace)
  File "<scratch>/voc-datalake/lambda/api/settings_handler.py", line 1836, in _drafted_logo_key
    raise ValidationError('logo_id: that logo file was not found; use the logo again')
shared.exceptions.ValidationError: logo_id: that logo file was not found; use the logo again
INFO     test-voc-api:api.py:442 Validation error: logo_id: that logo file was not found; use the logo again
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_design_objects_workspace.py::test_a_logo_another_scope_drafted_is_not_found_in_a_workspace
============================== 1 failed in 1.17s ===============================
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

============================== 1 passed in 0.81s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_design_objects_workspace.py .          [100%]

============================== 1 passed in 0.78s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_design_objects_workspace.py .          [100%]

============================== 1 passed in 0.79s ===============================
```

## Reasons

- **tests_item**: a logo another scope drafted, saved in A, is answered exactly as one that exists nowhere (a 400), and nothing changes.
- **real_path**: the settings Lambda's own routes and worker over moto's tables and S3 (the cross-workspace settings world), with the handler's own scope, keys, gate and the workspace layer; the seam's `RESOLVE` set on by the test, as the flip will set it. Only CloudFront's signer and the worker's invoke are faked (the edges).
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected statuses, prefixes, keys, rows and objectives are the test's literals or rows and
  objects read back from moto, not values the code computed.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/api/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree f9877e61 at c92ac348a (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval3/1: on train 4 (4346cfeed): 7.341.00 (voc-mp-i's follow-ups 2) changed this test's file (its cases, helpers and two fixed tests), so its digest moved; its assertions are unchanged. 7.341.00 rewrote the code around the recorded break, so the same change was made again on today's code; the diff above is that one. The Break above is the recorded one, replayed; the Red and Green above are this run's.
