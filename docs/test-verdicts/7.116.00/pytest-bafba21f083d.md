---
item: 7.116.00
test: voc-datalake/lambda/api/test/test_decision_routes_workspace.py::test_a_members_decision_lands_in_their_workspaces_project_and_is_edited_there
digest: e6bd7d14e19233140ced9e6f9ce06ad538356328df6f610b0faa0839b9dc62af
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-d/author
sha: 43aa2230cf21bc254688b50abdda96355a069c94
tree: 04d61e96e75ad613745f44188aa8cc567cdd763e
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A project's decision create and edit take the request's workspace through 7.103.00's seam (3h-S3c part 1): with the seam on, a workspace's decision and the evidence it cites live in that workspace's project only, another workspace's member and a non-member get the one 404 before any read, and Pursue stays refused in a workspace under 3h-S8. With the seam off, as in every deployment until the flip, nothing changes: a decision is the deployment's whatever the header names.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_decision_routes_workspace.py::test_a_members_decision_lands_in_their_workspaces_project_and_is_edited_there
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at cf863f02f, the carry's base.
of the change (tree 0c65aa10 on 6df974e61, after 7.118.00 changed the helper suite it imports, `git show :PATH`), on Python 3.15.2. The author's tree was not edited.

## Break

The create passes no workspace again (`workspace=None`), as before this release.

```diff
diff --git a/voc-datalake/lambda/api/projects_handler.py b/voc-datalake/lambda/api/projects_handler.py
--- a/voc-datalake/lambda/api/projects_handler.py
+++ b/voc-datalake/lambda/api/projects_handler.py
@@ -1502,7 +1502,7 @@
     """Create a decision document (edit access, enforced by the project middleware), in the request's scope."""
     workspace = _request_scope().workspace
     return decision_records.create_decision(get_projects_table(), project_id, json_object_body(app), _request_caller(),
-                                            workspace=workspace)
+                                            workspace=None)
 
 
 @app.put("/projects/<project_id>/decisions/<document_id>")
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_ test_a_members_decision_lands_in_their_workspaces_project_and_is_edited_there _
voc-datalake/lambda/api/test/test_decision_routes_workspace.py:158: in test_a_members_decision_lands_in_their_workspaces_project_and_is_edited_there
    assert status == 200
E   assert 400 == 200
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"answer:442","message":"Validation error: evidence.document_ids names 1 document(s) not in this project","timestamp":"2026-12-06 12:00:00,608+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='274947244519984'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='274947244520320'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='274947286645264'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='274947244519312'>","workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"lambda_handler:6104","message":"Returning response","timestamp":"2026-12-06 12:00:00,609+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='274947244519984'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='274947244520320'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='274947286645264'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='274947244519312'>","status_code":400,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-06 12:00:00,609+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='274947244519984'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='274947286645264'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='274947244519312'>","cpu_ms":11.1,"wall_ms":11.1,"cpu_pct_of_allocation":691.0,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"_aws":{"Timestamp":1796558400609,"CloudWatchMetrics":[{"Namespace":"VoC","Dimensions":[["function_name","service"]],"Metrics":[{"Name":"ColdStart","Unit":"Count"}]}]},"function_name":"<MagicMock name='mock.lambda_context.function_name' id='274947244519984'>","service":"test-voc-api","ColdStart":[1.0]}
------------------------------ Captured log call -------------------------------
ERROR    aws_lambda_powertools.tracing.tracer:tracer.py:720 Exception received from 'projects_handler.api_create_decision' method
Traceback (most recent call last):
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/tracing/tracer.py", line 712, in decorate
    response = method(*args, **kwargs)
  File "<scratch>/voc-datalake/lambda/api/projects_handler.py", line 1514, in api_create_decision
    return decision_records.create_decision(get_projects_table(), project_id, json_object_body(app), _request_caller(),
           ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
                                            workspace=None)
                                            ^^^^^^^^^^^^^^^
  File "<scratch>/voc-datalake/lambda/shared/decision_records.py", line 209, in create_decision
    _require_documents_exist(table, project_id, fields['evidence']['document_ids'], workspace=workspace)
    ~~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<scratch>/voc-datalake/lambda/shared/decision_records.py", line 197, in _require_documents_exist
    raise ValidationError(f'evidence.document_ids names {len(missing)} document(s) not in this project')
shared.exceptions.ValidationError: evidence.document_ids names 1 document(s) not in this project
INFO     test-voc-api:api.py:442 Validation error: evidence.document_ids names 1 document(s) not in this project
INFO     test-voc-api:projects_handler.py:6104 Returning response
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_decision_routes_workspace.py::test_a_members_decision_lands_in_their_workspaces_project_and_is_edited_there
============================== 1 failed in 0.70s ===============================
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

voc-datalake/lambda/api/test/test_decision_routes_workspace.py .         [100%]

============================== 1 passed in 0.71s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_decision_routes_workspace.py .         [100%]

============================== 1 passed in 0.67s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_decision_routes_workspace.py .         [100%]

============================== 1 passed in 0.68s ===============================
```

## Reasons

- **Tests the item.** A's editor creates a decision citing A's own document and edits it, in A. The test asserts
  the 200s, the row's key in A's partition only, the edit's revision and verdict stored there, A's `document_count`
  raised and the deployment's untouched, and no deployment-scope row but its own project's.
- **Fails on the break.** Without the scope the create reads the deployment's partition, where A's project and its
  evidence do not exist: line 158, a 400 for A's own document.
- **Real path.** `projects_handler`'s routes run end to end through the seam, the workspace resolver and the
  project gate over a moto table (the store edge), the identity provider a test double; the seam's `RESOLVE` is
  turned on by the fixture (off in the seam-off case), as the flip will.
- **Not a tautology.** Statuses, error texts and keys are literals or rows read back from the table, not values the
  code under test computed.
- **Stable.** Green 3/3 after the restore (and the whole file, 18 passed, before the breaks); moto, no clock or
  sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Re-recorded.** Moved to 328e8c631 (tree ab7912ea) when this release was carried onto origin: its test file, the suite it imports and every product file of the break are byte-identical to the tree judged (0c65aa10), so the break, the red and the greens above stand.
- **Re-recorded** by voc-eval/127 on voc-lead's carry of voc-mp-e's c81839e23 as 7.220.00 (tree 88ca6bd6, at 24f3a1e74): its file or one it imports changed (S8-4's suites and fixtures), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/145 on voc-lead's carry of voc-mp-e's 19987656c as 7.237.00 (tree 9f0816e9, at cf863f02f): S8-5b's workspace threading changed this test's file, which moved its digest; the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/220 on voc-lead's carry of voc-mp-e's 3h-S12a-1 as 7.294.00 (tree 8aeb3bca, at 2c21dbb4c): its file or one it imports changed (the projects' switch: the request scope and its fixtures), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/221 on voc-lead's carry of voc-mp-e's 3h-S12a-1 as 7.294.00 (tree 70fee7cb, at 2c21dbb4c): its file or one it imports changed (the projects' switch and its landing fix: the request scope, its refusal's sentence and fixtures), which moved its digest. The Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree 3ae5d0e2 at bd21202f1 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/228 on voc-lead's carry of the five (7.306.00 to 7.310.00) and its landing fixes (tree 447d95b6, at 1af767042): its file or one it imports changed (S12a-2a's 409 for a request naming no workspace, and the landing's suite fixes), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/231 on voc-lead's train (7.320.00 to 7.337.01 and its landing fixes, at 3a35cad73): a file it reads changed on the train, which moved its digest. The Break, Red and Green above are this run's, the break the earlier verdict's own, applied to the file as it is now.
- **Re-recorded** by voc-eval3/1: Re-recorded at train 7's frozen f7af9095d (voc-mp-g's S7 series, 7.351.00 to 7.359.00, and its landing fixes moved this test's digest): the verdict's own break replayed on today's code, red at its assertion, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 16's frozen sha (43aa2230c): the entry moved with the S7 stack's and the landing fixes' edits to its test file or the files it reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
