---
item: 7.313.00
test: voc-datalake/lambda/api/test/test_design_objects_workspace.py::test_a_workspace_uses_its_own_references_rendered_logo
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_design_objects_workspace.py::test_a_workspace_uses_its_own_references_rendered_logo
```

Every run below is this command, run from the root of a scratch tree checked out at f55325f6b (the carry's base) whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carried staged tree (`diff -rq` empty). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

"Use this logo" in a workspace writes the drafted logo under the deployment's prefix. In the scratch tree:

```diff
diff --git a/voc-datalake/lambda/api/settings_handler.py b/voc-datalake/lambda/api/settings_handler.py
index d103004dd..30a212e66 100644
--- a/voc-datalake/lambda/api/settings_handler.py
+++ b/voc-datalake/lambda/api/settings_handler.py
@@ -2116,7 +2116,7 @@ def use_reference_logo_route(ref_id: str):
         # The company-logo cap (the upload route's too): every saved logo can be inlined into a prototype.
         raise ValidationError(design_logo.COMPANY_LOGO_TOO_LARGE)
     key = design_references.upload_key(company_context.new_id('logo'), design_logo.LOGO_EXTENSIONS[content_type],
-                                       workspace=workspace)
+                                       workspace=None)
     get_s3_client().put_object(Bucket=RAW_DATA_BUCKET, Key=key, Body=data, ContentType=content_type)
     logger.info('Design reference logo drafted', extra={'content_type': content_type, 'bytes': len(data)})
     return {'logo_id': key.removeprefix(design_assets.design_prefix(workspace)), 'logo_url': _signed_logo_url(key)}
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
____________ test_a_workspace_uses_its_own_references_rendered_logo ____________
voc-datalake/lambda/api/test/test_design_objects_workspace.py:351: in test_a_workspace_uses_its_own_references_rendered_logo
    assert f'{A_PREFIX}{body["logo_id"]}' in _keys()
E   AssertionError: assert 'ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8/company-context/design/company-context/design/logo_7e2ead106bae.png' in ['company-context/design/logo_7e2ead106bae.png', 'ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8/company-context/design/logo_preview_ref_0000000000a1.png']
E    +  where ['company-context/design/logo_7e2ead106bae.png', 'ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8/company-context/design/logo_preview_ref_0000000000a1.png'] = _keys()
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"use_reference_logo_route:2123","message":"Design reference logo drafted","timestamp":"2026-12-11 12:00:00,789+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='259490032267824'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='259490025980656'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='259490025981328'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='259490025981664'>","content_type":"image/png","bytes":72,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-11 12:00:00,790+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='259490032267824'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='259490025981328'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='259490025981664'>","cpu_ms":11.1,"wall_ms":11.1,"cpu_pct_of_allocation":690.9,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"_aws":{"Timestamp":1796990400791,"CloudWatchMetrics":[{"Namespace":"VoC","Dimensions":[["function_name","service"]],"Metrics":[{"Name":"ColdStart","Unit":"Count"}]}]},"function_name":"<MagicMock name='mock.lambda_context.function_name' id='259490032267824'>","service":"test-voc-api","ColdStart":[1.0]}
------------------------------ Captured log call -------------------------------
INFO     test-voc-api:settings_handler.py:2123 Design reference logo drafted
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_design_objects_workspace.py::test_a_workspace_uses_its_own_references_rendered_logo
============================== 1 failed in 0.89s ===============================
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

============================== 1 passed in 0.84s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_design_objects_workspace.py .          [100%]

============================== 1 passed in 0.85s ===============================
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

- **tests_item**: "Use this logo" on A's reference's rendered logo drafts a logo object under A's own prefix.
- **real_path**: the settings Lambda's own routes and worker over moto's tables and S3 (the cross-workspace settings world), with the handler's own scope, keys, gate and the workspace layer; the seam's `RESOLVE` set on by the test, as the flip will set it. Only CloudFront's signer and the worker's invoke are faked (the edges).
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected statuses, prefixes, keys, rows and objectives are the test's literals or rows and
  objects read back from moto, not values the code computed.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/api/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree f9877e61 at c92ac348a (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval3/1: on train 4 (4346cfeed): 7.341.00 (voc-mp-i's follow-ups 2) changed this test's file (its cases, helpers and two fixed tests), so its digest moved; its assertions are unchanged. 7.341.00 rewrote the code around the recorded break, so the same change was made again on today's code; the diff above is that one. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 28's frozen sha (f8fa1920e) with voc-lead's four landing fixes staged (tree b769940a): the entry moved with the train's edits to the files its test reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 32's frozen sha (07e3d7e4e, nothing staged): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 32's frozen sha (07e3d7e4e) with voc-lead's landing fixes staged (tree 5f4804ab): the entry moved with the staged test helper (cross_workspace_worlds.py, 04:44) its test loads The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 33's frozen sha (418943abe) with voc-lead's landing fix staged (tree 1dfa6384): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
