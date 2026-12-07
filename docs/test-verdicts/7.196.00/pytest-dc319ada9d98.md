---
item: 7.196.00
test: voc-datalake/lambda/api/test/test_document_assists_workspace.py::test_a_proposal_pass_saved_in_its_workspace_is_recorded_as_that_revise
digest: 69b0e98c0d7b33e04d323bf28cca64aae227096c5715a6d3fce34e6f0e9f5c1d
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

A document's two assists take their workspace (3h-S8 part 3), behind the projects seam: with `RESOLVE` on, a member's persona review asks their workspace's personas (or its company library) and files its comments in the document's series there, and "Revise from comments" reads that workspace's threads and evidence and writes its version and marks there; a proposal's save reads its pass in the same workspace. With the seam off, as in every deployment until the flip, everything is the deployment's as before.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_document_assists_workspace.py::test_a_proposal_pass_saved_in_its_workspace_is_recorded_as_that_revise
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at cf863f02f, the carry's base.

## Break

A proposal's save looks its pass up in the deployment's job partition whatever the request's scope.

```diff
diff --git a/voc-datalake/lambda/api/projects_handler.py b/voc-datalake/lambda/api/projects_handler.py
--- a/voc-datalake/lambda/api/projects_handler.py
+++ b/voc-datalake/lambda/api/projects_handler.py
@@ -1612,7 +1612,7 @@
     workspace = _request_scope().workspace
     _require_autonomous_edit_allowed(project_id, document_id, workspace)
     proposal = None if revise_job_id is None else document_revision.ProposalSave(
-        job_id=revise_job_id, job=_project_job_row(project_id, revise_job_id, workspace=workspace),
+        job_id=revise_job_id, job=_project_job_row(project_id, revise_job_id, workspace=None),
         caller_sub=_request_caller().subject, actor=actor_from_event(app.current_event.raw_event))
     return update_document(project_id, document_id, body, proposal=proposal, workspace=workspace)
 
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
____ test_a_proposal_pass_saved_in_its_workspace_is_recorded_as_that_revise ____
voc-datalake/lambda/api/test/test_document_assists_workspace.py:284: in test_a_proposal_pass_saved_in_its_workspace_is_recorded_as_that_revise
    assert status == 200, answer
E   AssertionError: {'success': False, 'error': 'That revision was not found in this project', 'code': 'revise_refused'}
E   assert 400 == 200
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"lambda_handler:6104","message":"Returning response","timestamp":"2026-12-06 12:00:00,714+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='278120026768448'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='278120026768784'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='278120026769120'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='278120026769456'>","status_code":202,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-06 12:00:00,715+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='278120026768448'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='278120026769120'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='278120026769456'>","cpu_ms":22.8,"wall_ms":22.8,"cpu_pct_of_allocation":691.0,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"_aws":{"Timestamp":1796558400715,"CloudWatchMetrics":[{"Namespace":"VoC","Dimensions":[["function_name","service"]],"Metrics":[{"Name":"ColdStart","Unit":"Count"}]}]},"function_name":"<MagicMock name='mock.lambda_context.function_name' id='278120026768448'>","service":"test-voc-api","ColdStart":[1.0]}
{"level":"INFO","location":"run:381","message":"Assist completed","timestamp":"2026-12-06 12:00:00,729+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='278120026768448'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='278120026768784'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='278120026769120'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='278120026769456'>","job_type":"assist_revise_from_comments","workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"answer:442","message":"Validation error: That revision was not found in this project","timestamp":"2026-12-06 12:00:00,746+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='278120026768448'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='278120026768784'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='278120026769120'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='278120026769456'>","workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"lambda_handler:6104","message":"Returning response","timestamp":"2026-12-06 12:00:00,747+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='278120026768448'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='278120026768784'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='278120026769120'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='278120026769456'>","status_code":400,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-06 12:00:00,747+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='278120026768448'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='278120026769120'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='278120026769456'>","cpu_ms":13.3,"wall_ms":14.0,"cpu_pct_of_allocation":658.2,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
------------------------------ Captured log call -------------------------------
INFO     test-voc-api:projects_handler.py:6104 Returning response
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
INFO     test-voc-api:assist_jobs.py:381 Assist completed
ERROR    aws_lambda_powertools.tracing.tracer:tracer.py:720 Exception received from 'projects.update_document' method
Traceback (most recent call last):
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/tracing/tracer.py", line 712, in decorate
    response = method(*args, **kwargs)
  File "<scratch>/voc-datalake/lambda/api/projects.py", line 3505, in update_document
    revise = verify_saved_proposal(proposal, project_id=project_id, document=document, content=str(content))
  File "<scratch>/voc-datalake/lambda/shared/document_revision.py", line 582, in verify_saved_proposal
    raise _refused(REVISION_NOT_FOUND)
shared.exceptions.ValidationError: That revision was not found in this project
ERROR    aws_lambda_powertools.tracing.tracer:tracer.py:720 Exception received from 'projects_handler.api_update_document' method
Traceback (most recent call last):
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/tracing/tracer.py", line 712, in decorate
    response = method(*args, **kwargs)
  File "<scratch>/voc-datalake/lambda/api/projects_handler.py", line 1627, in api_update_document
    return update_document(project_id, document_id, body, proposal=proposal, workspace=workspace)
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/tracing/tracer.py", line 712, in decorate
    response = method(*args, **kwargs)
  File "<scratch>/voc-datalake/lambda/api/projects.py", line 3505, in update_document
    revise = verify_saved_proposal(proposal, project_id=project_id, document=document, content=str(content))
  File "<scratch>/voc-datalake/lambda/shared/document_revision.py", line 582, in verify_saved_proposal
    raise _refused(REVISION_NOT_FOUND)
shared.exceptions.ValidationError: That revision was not found in this project
INFO     test-voc-api:api.py:442 Validation error: That revision was not found in this project
INFO     test-voc-api:projects_handler.py:6104 Returning response
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_document_assists_workspace.py::test_a_proposal_pass_saved_in_its_workspace_is_recorded_as_that_revise
============================== 1 failed in 0.84s ===============================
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

voc-datalake/lambda/api/test/test_document_assists_workspace.py .        [100%]

============================== 1 passed in 0.83s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_document_assists_workspace.py .        [100%]

============================== 1 passed in 0.80s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_document_assists_workspace.py .        [100%]

============================== 1 passed in 0.80s ===============================
```

## Reasons

- **Tests the item.** An AI-assisted pass in A proposes; saving the proposal through the document's edit in A must record the new version as that pass's revise.
- **Real path.** The projects API runs end to end through the seam, the workspace resolver and the project gate over moto tables (the store edge), each scope with its own document, series, personas and feedback; the worker's run and the model calls are driven or recorded by the suite. `RESOLVE` is turned on by the fixture, as the flip will.
- **Not a tautology.** The expected statuses, keys and texts are literals of the test or rows read back from the tables, not values the code under test computed.
- **Fails on the break.** With the pass looked up in the deployment's partition, it is not found and the save is refused (line 284).
- **Stable.** Green 3/3 after the restore (and its file, 22 passed, before the breaks); no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Re-recorded** by voc-eval/145 on voc-lead's carry of voc-mp-e's 19987656c as 7.237.00 (tree 9f0816e9, at cf863f02f): S8-5b's workspace threading changed this test's file, which moved its digest; the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/220 on voc-lead's carry of voc-mp-e's 3h-S12a-1 as 7.294.00 (tree 8aeb3bca, at 2c21dbb4c): its file or one it imports changed (the projects' switch: the request scope and its fixtures), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/221 on voc-lead's carry of voc-mp-e's 3h-S12a-1 as 7.294.00 (tree 70fee7cb, at 2c21dbb4c): its file or one it imports changed (the projects' switch and its landing fix: the request scope, its refusal's sentence and fixtures), which moved its digest. The Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree 3ae5d0e2 at bd21202f1 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/228 on voc-lead's carry of the five (7.306.00 to 7.310.00) and its landing fixes (tree 447d95b6, at 1af767042): its file or one it imports changed (S12a-2a's 409 for a request naming no workspace, and the landing's suite fixes), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/231 on voc-lead's train (7.320.00 to 7.337.01 and its landing fixes, at 3a35cad73): a file it reads changed on the train, which moved its digest. The Break, Red and Green above are this run's, the break the earlier verdict's own, applied to the file as it is now.
- **Re-recorded** by voc-eval3/1: Re-recorded at train 7's frozen f7af9095d (voc-mp-g's S7 series, 7.351.00 to 7.359.00, and its landing fixes moved this test's digest): the verdict's own break replayed on today's code, red at its assertion, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 16's frozen sha (43aa2230c): the entry moved with the S7 stack's and the landing fixes' edits to its test file or the files it reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
