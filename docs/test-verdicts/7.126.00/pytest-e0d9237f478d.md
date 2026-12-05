---
item: 7.126.00
test: voc-datalake/lambda/api/test/test_deletes_workspace.py::test_a_members_document_delete_removes_their_workspaces_document_only
digest: 099986136b7a7a4261de0207c8efb5cdd0f4c9355e18a96e922ecd9dc01f482f
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-d/author
sha: 3a35cad73b128a20ffa7b746ada12ae80d8581e5
tree: 6d50bd377617f86a683cd066d7f8637b37b34377
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A project's document delete and persona delete take the request's workspace through 7.103.00's seam (3h-S4 part 1): with the seam on, a member's delete removes the workspace's own document, or its persona and avatar, and nothing of the deployment's or another workspace's; the delete's record names its workspace; a prototype's delete stays refused in a workspace (its HTML is the prototype builder's) and deletes nothing; a workspace viewer deletes nothing; a caller outside the workspace gets the one 404 before any read. With the seam off, as in every deployment until the flip, both deletes are the deployment's as before.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_deletes_workspace.py::test_a_members_document_delete_removes_their_workspaces_document_only
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at cf863f02f, the carry's base.
of the change (tree 4338aa6b on voc-mp-d's 024bd630f, `git show :PATH`), on Python 3.15.2. Recorded at 31cd8ce0d
(7.116.00, on origin and an ancestor of the author's HEAD), as voc-lead asked. The author's tree was not edited.

## Break

The document delete's project key is the deployment's again.

```diff
diff --git a/voc-datalake/lambda/api/projects.py b/voc-datalake/lambda/api/projects.py
--- a/voc-datalake/lambda/api/projects.py
+++ b/voc-datalake/lambda/api/projects.py
@@ -3460,7 +3460,7 @@
     if not projects_table:
         raise ConfigurationError('Projects table not configured')
 
-    project_key = project_pk(project_id, workspace=workspace)
+    project_key = project_pk(project_id, workspace=None)
     items = _query_partition_items(project_key)
     document = _require_document(next(
         (
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
____ test_a_members_document_delete_removes_their_workspaces_document_only _____
voc-datalake/lambda/api/test/test_deletes_workspace.py:159: in test_a_members_document_delete_removes_their_workspaces_document_only
    assert (status, answer) == (200, {'success': True})
E   AssertionError: assert (404, {'succe...t not found'}) == (200, {'success': True})
E     
E     At index 0 diff: 404 != 200
E     Use -v to get more diff
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"answer:442","message":"Not found: Document not found","timestamp":"2026-12-05 12:00:00,691+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='279025007954640'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='279025007954976'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='279025007955312'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='279025007955648'>","workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"lambda_handler:6083","message":"Returning response","timestamp":"2026-12-05 12:00:00,692+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='279025007954640'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='279025007954976'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='279025007955312'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='279025007955648'>","status_code":404,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-05 12:00:00,692+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='279025007954640'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='279025007955312'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='279025007955648'>","cpu_ms":11.8,"wall_ms":11.8,"cpu_pct_of_allocation":690.9,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"_aws":{"Timestamp":1796472000692,"CloudWatchMetrics":[{"Namespace":"VoC","Dimensions":[["function_name","service"]],"Metrics":[{"Name":"ColdStart","Unit":"Count"}]}]},"function_name":"<MagicMock name='mock.lambda_context.function_name' id='279025007954640'>","service":"test-voc-api","ColdStart":[1.0]}
------------------------------ Captured log call -------------------------------
ERROR    aws_lambda_powertools.tracing.tracer:tracer.py:720 Exception received from 'projects.delete_document' method
Traceback (most recent call last):
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/tracing/tracer.py", line 712, in decorate
    response = method(*args, **kwargs)
  File "<scratch>/voc-datalake/lambda/api/projects.py", line 3571, in delete_document
    document = _require_document(next(
        (
    ...<3 lines>...
        None,
    ))
  File "<scratch>/voc-datalake/lambda/api/projects.py", line 897, in _require_document
    raise NotFoundError('Document not found')
shared.exceptions.NotFoundError: Document not found
ERROR    aws_lambda_powertools.tracing.tracer:tracer.py:720 Exception received from 'projects_handler.api_delete_document' method
Traceback (most recent call last):
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/tracing/tracer.py", line 712, in decorate
    response = method(*args, **kwargs)
  File "<scratch>/voc-datalake/lambda/api/projects_handler.py", line 1640, in api_delete_document
    return delete_document(project_id, document_id, workspace=_request_scope().workspace, actor=_delete_actor())
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/tracing/tracer.py", line 712, in decorate
    response = method(*args, **kwargs)
  File "<scratch>/voc-datalake/lambda/api/projects.py", line 3571, in delete_document
    document = _require_document(next(
        (
    ...<3 lines>...
        None,
    ))
  File "<scratch>/voc-datalake/lambda/api/projects.py", line 897, in _require_document
    raise NotFoundError('Document not found')
shared.exceptions.NotFoundError: Document not found
INFO     test-voc-api:api.py:442 Not found: Document not found
INFO     test-voc-api:projects_handler.py:6083 Returning response
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_deletes_workspace.py::test_a_members_document_delete_removes_their_workspaces_document_only
============================== 1 failed in 0.79s ===============================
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

voc-datalake/lambda/api/test/test_deletes_workspace.py .                 [100%]

============================== 1 passed in 0.78s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_deletes_workspace.py .                 [100%]

============================== 1 passed in 0.75s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_deletes_workspace.py .                 [100%]

============================== 1 passed in 0.76s ===============================
```

## Reasons

- **Tests the item.** A's editor deletes A's document; it must be gone from A's project only, the deployment's and B's documents of the same id untouched. Broken, the delete looks in the deployment's project and answers 404 (line 154).
- **Real path.** The projects API runs end to end through the seam, the
  workspace resolver and the project gate over a moto table (the store edge), each scope with its own document, persona and avatar; the
  seam's `RESOLVE` is turned on by the fixture (off in the seam-off cases), as the flip will.
- **Not a tautology.** Statuses, texts and keys are literals or rows read back from the table.
- **Stable.** Green 3/3 after the restore (and the whole file, 17 passed, before the breaks); moto, no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Re-recorded** by voc-eval/127 on voc-lead's carry of voc-mp-e's c81839e23 as 7.220.00 (tree 88ca6bd6, at 24f3a1e74): its file or one it imports changed (S8-4's suites and fixtures), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/145 on voc-lead's carry of voc-mp-e's 19987656c as 7.237.00 (tree 9f0816e9, at cf863f02f): S8-5b's workspace threading changed this test's file, which moved its digest; the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/220 on voc-lead's carry of voc-mp-e's 3h-S12a-1 as 7.294.00 (tree 8aeb3bca, at 2c21dbb4c): its file or one it imports changed (the projects' switch: the request scope and its fixtures), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/221 on voc-lead's carry of voc-mp-e's 3h-S12a-1 as 7.294.00 (tree 70fee7cb, at 2c21dbb4c): its file or one it imports changed (the projects' switch and its landing fix: the request scope, its refusal's sentence and fixtures), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/224 on voc-lead's carry of voc-mp-g's 3h-S7 slices (7.297.00-7.299.00; tree 7074298d, at dd26f0997): its file changed (the prototypes' pins, store and delete take their workspace; the ratchets' counts), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/225 on voc-lead's carry of voc-mp-g's 3h-S7 slices (7.297.00-7.299.00; tree 65319a22, at dd26f0997): its file changed (the prototypes' pins, store and delete take their workspace; the ratchets' counts), which moved its digest. The Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree 3ae5d0e2 at bd21202f1 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/228 on voc-lead's carry of the five (7.306.00 to 7.310.00) and its landing fixes (tree 447d95b6, at 1af767042): its file or one it imports changed (S12a-2a's 409 for a request naming no workspace, and the landing's suite fixes), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: on the train at 3a35cad73: 7.324.00 (3h-S4 part 2, a project's delete in a workspace) and its landing fixes changed this test's file or a test module it imports, so its digest moved; its assertions are unchanged. The Break above is the recorded one, replayed; the Red and Green above are this run's.
