---
item: 7.323.00
test: voc-datalake/lambda/api/test/test_design_objects_workspace.py::test_a_workspaces_archive_whose_record_cannot_be_written_deletes_nothing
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

Company context per workspace, part 2b's two follow-ups, behind the projects' switch (`RESOLVE`).
- A workspace's archive of a design reference writes its `AUDIT#WS#{ws}` row (`design_reference_copies`) before it
  deletes the reference's read copies: a record refused is a 500 with every copy kept, and a retry records and
  deletes; an S3 refusal after the record leaves the attempt recorded. The deployment's archive is unchanged.
- The settings worker reads a workspace's design-tool tokens strictly: one that cannot be read (an SSM fault or
  throttle) records "The design-tool tokens could not be read; try Fetch again" and fetches nothing
  (`design_references.DepsUnavailable`), never a token-less read. The design system's view stays lenient.
- With the switch off, the deployment's, as before.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_design_objects_workspace.py::test_a_workspaces_archive_whose_record_cannot_be_written_deletes_nothing
```

Every run below is this command, run from the root of a scratch tree checked out at c92ac348a (the author's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

A workspace's record that cannot be written no longer stops the delete. In the scratch tree:

```diff
diff --git a/voc-datalake/lambda/api/settings_handler.py b/voc-datalake/lambda/api/settings_handler.py
index d103004dd..89b2711b4 100644
--- a/voc-datalake/lambda/api/settings_handler.py
+++ b/voc-datalake/lambda/api/settings_handler.py
@@ -2016,7 +2016,7 @@ def _delete_reference_copies(table: Any, ref_id: str, workspace: WorkspaceScope
             _record_in_workspace(workspace, REFERENCE_COPIES_DELETE_KIND, {'actor': actor, 'target': target})
         except (ClientError, BotoCoreError) as e:
             logger.exception("A workspace's reference copies' delete could not be recorded")
-            raise ServiceError('The reference is archived, but its copies could not be removed; try again') from e
+            pass
     if RAW_DATA_BUCKET:
         try:
             s3 = get_s3_client()
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
___ test_a_workspaces_archive_whose_record_cannot_be_written_deletes_nothing ___
voc-datalake/lambda/api/test/test_design_objects_workspace.py:275: in test_a_workspaces_archive_whose_record_cannot_be_written_deletes_nothing
    assert status == 500
E   assert 200 == 500
----------------------------- Captured stdout call -----------------------------
{"level":"ERROR","location":"_delete_reference_copies:2020","message":"A workspace's reference copies' delete could not be recorded","timestamp":"2026-12-11 12:00:00,745+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='263537868765040'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='263537868765376'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='263537868765712'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='263537868766048'>","workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8","exception":"Traceback (most recent call last):\n  File \"<scratch>/voc-datalake/lambda/api/settings_handler.py\", line 2018, in _delete_reference_copies\n    _record_in_workspace(workspace, REFERENCE_COPIES_DELETE_KIND, {'actor': actor, 'target': target})\n    ~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^\n  File \"<scratch>/voc-datalake/lambda/api/settings_handler.py\", line 2039, in _record_in_workspace\n    put_new_audit_row(configured_table(get_workspaces_table(), 'Workspaces'), {\n    ~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^\n        'pk': audit_key(workspace.ws), 'sk': audit_sort_key(at), 'kind': kind, **fields, 'at': at})\n        ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^\n  File \"<scratch>/voc-datalake/lambda/api/test/test_design_objects_workspace.py\", line 270, in refuse_once\n    raise refusals.pop()\nbotocore.exceptions.ClientError: An error occurred (ProvisionedThroughputExceededException) when calling the PutItem operation: x","exception_name":"ClientError","stack_trace":{"type":"ClientError","value":"An error occurred (ProvisionedThroughputExceededException) when calling the PutItem operation: x","module":"botocore.exceptions","frames":[{"file":"<scratch>/voc-datalake/lambda/api/settings_handler.py","line":2018,"function":"_delete_reference_copies","statement":"_record_in_workspace(workspace, REFERENCE_COPIES_DELETE_KIND, {'actor': actor, 'target': target})"},{"file":"<scratch>/voc-datalake/lambda/api/settings_handler.py","line":2039,"function":"_record_in_workspace","statement":"put_new_audit_row(configured_table(get_workspaces_table(), 'Workspaces'), {"},{"file":"<scratch>/voc-datalake/lambda/api/test/test_design_objects_workspace.py","line":270,"function":"refuse_once","statement":"raise refusals.pop()"}]}}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-11 12:00:00,771+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='263537868765040'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='263537868765712'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='263537868766048'>","cpu_ms":36.8,"wall_ms":36.8,"cpu_pct_of_allocation":691.0,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"_aws":{"Timestamp":1796990400772,"CloudWatchMetrics":[{"Namespace":"VoC","Dimensions":[["function_name","service"]],"Metrics":[{"Name":"ColdStart","Unit":"Count"}]}]},"function_name":"<MagicMock name='mock.lambda_context.function_name' id='263537868765040'>","service":"test-voc-api","ColdStart":[1.0]}
------------------------------ Captured log call -------------------------------
ERROR    test-voc-api:settings_handler.py:2020 A workspace's reference copies' delete could not be recorded
Traceback (most recent call last):
  File "<scratch>/voc-datalake/lambda/api/settings_handler.py", line 2018, in _delete_reference_copies
    _record_in_workspace(workspace, REFERENCE_COPIES_DELETE_KIND, {'actor': actor, 'target': target})
    ~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<scratch>/voc-datalake/lambda/api/settings_handler.py", line 2039, in _record_in_workspace
    put_new_audit_row(configured_table(get_workspaces_table(), 'Workspaces'), {
    ~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
        'pk': audit_key(workspace.ws), 'sk': audit_sort_key(at), 'kind': kind, **fields, 'at': at})
        ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<scratch>/voc-datalake/lambda/api/test/test_design_objects_workspace.py", line 270, in refuse_once
    raise refusals.pop()
botocore.exceptions.ClientError: An error occurred (ProvisionedThroughputExceededException) when calling the PutItem operation: x
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_design_objects_workspace.py::test_a_workspaces_archive_whose_record_cannot_be_written_deletes_nothing
============================== 1 failed in 0.87s ===============================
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

============================== 1 passed in 0.83s ===============================
```

## Reasons

- **tests_item**: with A's audit put refused once, A's archive answers 500 with every copy kept and the row archived, and the retry records and deletes.
- **real_path**: the settings Lambda's own `DELETE /settings/design-system/references/{id}` through its Powertools app (the company-context world of test_company_context_workspace.py: workspaces A and B, the settings and workspaces tables and the raw bucket in moto), with the handler's own scope, gate, archive, S3 delete (`design_logo.delete_previews`, `design_icons.stored_icon_keys`) and audit put (refused once by a wrapper of the real `put_new_audit_row`). The seam's `RESOLVE` is set on by the test, as the flip will set it.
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
