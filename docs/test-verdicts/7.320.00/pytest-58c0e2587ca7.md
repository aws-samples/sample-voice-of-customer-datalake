---
item: 7.320.00
test: voc-datalake/lambda/api/test/test_design_objects_workspace.py::test_a_workspaces_archive_deletes_its_own_copies_only_and_records_it_in_the_workspace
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

Company context per workspace, part 2b, its first slice, behind the projects' switch (`RESOLVE`).
- A workspace admin's archive of one of its own design references also deletes that reference's read copies (its logo
  previews, the sanitised SVG, its copied icons; every version) under the workspace's own
  `ws/{ws}/company-context/design/`, never the deployment's or another workspace's copies under the same id, nor the
  upload; and records it in the workspace's audit (`AUDIT#WS#{ws}`, kind `design_reference_copies`).
- S3 refusing the delete answers 503 with the row archived (safe to repeat). Since 7.323.00 the workspace's record is
  written before the delete, so the attempt is recorded.
- The settings role's one version-delete statement names `logo_preview_*` and `icons_*` under one workspace id, beside
  the deployment's.
- With the switch off, the deployment's archive, as before.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_design_objects_workspace.py::test_a_workspaces_archive_deletes_its_own_copies_only_and_records_it_in_the_workspace
```

Every run below is this command, run from the root of a scratch tree checked out at c92ac348a (the author's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

A workspace's archive deletes no copies and records nothing (7.313.00's rule put back). In the scratch tree:

```diff
diff --git a/voc-datalake/lambda/api/settings_handler.py b/voc-datalake/lambda/api/settings_handler.py
index d103004dd..e2623aedf 100644
--- a/voc-datalake/lambda/api/settings_handler.py
+++ b/voc-datalake/lambda/api/settings_handler.py
@@ -1995,7 +1995,8 @@ def archive_design_reference_route(ref_id: str):
     item = _reference_or_404(table, ref_id, workspace)
     table_view(workspace, table).update_item(company_context.reference_key(ref_id, workspace=workspace),
                                              **_archive_update(item))
-    _delete_reference_copies(table, ref_id, workspace)
+    if workspace is None:
+        _delete_reference_copies(table, ref_id, workspace)
     return {'reference': _reference_answer(table, ref_id, workspace)}
 
 
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_ test_a_workspaces_archive_deletes_its_own_copies_only_and_records_it_in_the_workspace _
voc-datalake/lambda/api/test/test_design_objects_workspace.py:231: in test_a_workspaces_archive_deletes_its_own_copies_only_and_records_it_in_the_workspace
    assert _keys() == sorted(kept)
E   AssertionError: assert ['company-con...0a1.svg', ...] == ['company-con...0a1.png', ...]
E     
E     At index 3 diff: 'ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8/company-context/design/icons_ref_0000000000a1/d1.png' != 'ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8/company-context/design/upload_ref_0000000000a1.png'
E     Left contains 3 more items, first extra item: 'ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9/company-context/design/icons_ref_0000000000a1/d1.png'
E     Use -v to get more diff
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-11 12:00:00,784+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='261624581013920'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='261624581014592'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='261624581014928'>","cpu_ms":11.5,"wall_ms":11.5,"cpu_pct_of_allocation":691.0,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"_aws":{"Timestamp":1796990400785,"CloudWatchMetrics":[{"Namespace":"VoC","Dimensions":[["function_name","service"]],"Metrics":[{"Name":"ColdStart","Unit":"Count"}]}]},"function_name":"<MagicMock name='mock.lambda_context.function_name' id='261624581013920'>","service":"test-voc-api","ColdStart":[1.0]}
------------------------------ Captured log call -------------------------------
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_design_objects_workspace.py::test_a_workspaces_archive_deletes_its_own_copies_only_and_records_it_in_the_workspace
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

============================== 1 passed in 0.90s ===============================
```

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

============================== 1 passed in 0.90s ===============================
```

## Reasons

- **tests_item**: A's archive of its reference leaves exactly the deployment's and B's copies under the same id and A's upload (A's preview, SVG and icon gone), the row archived and the deployment's reference ready, and one `design_reference_copies` row in A's audit naming the reference and Ada (none in B's, no `AUDIT#delete`).
- **real_path**: the settings Lambda's own `DELETE /settings/design-system/references/{id}` through its Powertools app (the company-context world of test_company_context_workspace.py: workspaces A and B, the settings and workspaces tables and the raw bucket in moto), with the handler's own scope, gate, archive, S3 delete (`design_logo.delete_previews`, `design_icons.stored_icon_keys`) and audit put. The seam's `RESOLVE` is set on by the test, as the flip will set it.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected keys, statuses and audit fields are the test's literals or objects and rows read back from moto, not values the handler computed.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/api/test/` under the testpaths, with no skip mark.
- **Re-recorded** by voc-eval3/1: on train 4 (4346cfeed): 7.341.00 (voc-mp-i's follow-ups 2) changed this test's file (its cases, helpers and two fixed tests), so its digest moved; its assertions are unchanged. 7.341.00 rewrote the code around the recorded break, so the same change was made again on today's code; the diff above is that one. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 28's frozen sha (f8fa1920e) with voc-lead's four landing fixes staged (tree b769940a): the entry moved with the train's edits to the files its test reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 32's frozen sha (07e3d7e4e, nothing staged): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 32's frozen sha (07e3d7e4e) with voc-lead's landing fixes staged (tree 5f4804ab): the entry moved with the staged test helper (cross_workspace_worlds.py, 04:44) its test loads The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 33's frozen sha (418943abe) with voc-lead's landing fix staged (tree 1dfa6384): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
