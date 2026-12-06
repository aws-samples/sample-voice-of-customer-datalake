---
item: 7.196.00
test: voc-datalake/lambda/api/test/test_document_assists_workspace.py::test_a_members_document_assist_starts_its_job_in_their_workspace[revise]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_document_assists_workspace.py::test_a_members_document_assist_starts_its_job_in_their_workspace[revise]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at cf863f02f, the carry's base.

## Break

The assist's worker event names no workspace (`workspace=None` where the start hands the request's scope to the job store), so the job row is A's but its event does not name A.

```diff
diff --git a/voc-datalake/lambda/api/projects_handler.py b/voc-datalake/lambda/api/projects_handler.py
--- a/voc-datalake/lambda/api/projects_handler.py
+++ b/voc-datalake/lambda/api/projects_handler.py
@@ -877,7 +877,7 @@
     started = assist_jobs.start(
         project_pk(project_id, workspace=scope.workspace), job_type, config,
         worker_function=assist_jobs.worker_function(),
-        initiated_by=_request_caller().subject, project_id=project_id, workspace=scope.context,
+        initiated_by=_request_caller().subject, project_id=project_id, workspace=None,
     )
     return assist_jobs.accepted(started)
 
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
___ test_a_members_document_assist_starts_its_job_in_their_workspace[revise] ___
voc-datalake/lambda/api/test/test_document_assists_workspace.py:186: in test_a_members_document_assist_starts_its_job_in_their_workspace
    assert (status, keys, named) == (202, [(f'WS#{WS_A}#PROJECT#{P_A}', f'JOB#{answer["job_id"]}')], [WS_A])
E   AssertionError: assert (202, [('WS#w...90')], [None]) == (202, [('WS#w...2Y4A5B6C7D8'])
E     
E     At index 2 diff: [None] != ['ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8']
E     Use -v to get more diff
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"lambda_handler:6104","message":"Returning response","timestamp":"2026-12-06 12:00:00,748+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='281046694658464'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='281046694658800'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='281046694659136'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='281046694659472'>","status_code":202,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-06 12:00:00,749+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='281046694658464'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='281046694659136'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='281046694659472'>","cpu_ms":24.3,"wall_ms":24.4,"cpu_pct_of_allocation":691.0,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"_aws":{"Timestamp":1796558400749,"CloudWatchMetrics":[{"Namespace":"VoC","Dimensions":[["function_name","service"]],"Metrics":[{"Name":"ColdStart","Unit":"Count"}]}]},"function_name":"<MagicMock name='mock.lambda_context.function_name' id='281046694658464'>","service":"test-voc-api","ColdStart":[1.0]}
------------------------------ Captured log call -------------------------------
INFO     test-voc-api:projects_handler.py:6104 Returning response
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_document_assists_workspace.py::test_a_members_document_assist_starts_its_job_in_their_workspace[revise]
============================== 1 failed in 0.85s ===============================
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

============================== 1 passed in 0.78s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_document_assists_workspace.py .        [100%]

============================== 1 passed in 0.78s ===============================
```

## Reasons

- **Tests the item.** A's editor starts a revise in A: 202, the job row in A's partition, the event naming A.
- **Real path.** The projects API runs end to end through the seam, the workspace resolver and the project gate over moto tables (the store edge), each scope with its own document, series, personas and feedback; the worker's run and the model calls are driven or recorded by the suite. `RESOLVE` is turned on by the fixture, as the flip will.
- **Not a tautology.** The expected statuses, keys and texts are literals of the test or rows read back from the tables, not values the code under test computed.
- **Fails on the break.** With the event naming no workspace, the job row is A's but the event is not (line 186).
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
