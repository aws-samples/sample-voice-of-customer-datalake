---
item: 7.308.00
test: voc-datalake/lambda/api/test/test_comment_routes_workspace.py::test_with_the_seam_on_a_request_naming_no_workspace_reaches_no_deployment_thread
digest: 3ac8aa4a5e8803949a3efb5375ee0f2d67cdfedac1207139e65ed12d519494da
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-e/author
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

3h-S12a-2a, a deployment born on workspaces, its server half: with the projects' switch on, a project request that names no workspace is refused (409 `workspace_required`) before anything is read; the switch is recorded per deployment prefix in cdk.context.json, and a `-c` that contradicts the record fails the synth, naming the key to edit (a turn-off warning that it strands the workspaces' projects).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_comment_routes_workspace.py::test_with_the_seam_on_a_request_naming_no_workspace_reaches_no_deployment_thread
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `docs` were made equal to the carry's tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 1af767042, the carry's HEAD.

## Break

With the switch on, a request that names no workspace is served the deployment's rows (no 409).

```diff
diff --git a/voc-datalake/lambda/api/projects_handler.py b/voc-datalake/lambda/api/projects_handler.py
--- a/voc-datalake/lambda/api/projects_handler.py
+++ b/voc-datalake/lambda/api/projects_handler.py
@@ -547,7 +547,7 @@
     # A write resolves the membership from the table, never the warm cache; so does the picker (it answers addresses).
     fresh = (method not in ('GET', 'HEAD') and key not in _POSTED_READS) or key in _FRESH_READS
     scope = project_request_scope.project_scope(raw_event, fresh=fresh)
-    if scope.workspace is None and project_request_scope.RESOLVE:
+    if False:
         raise ConflictError(project_request_scope.WORKSPACE_REQUIRED,
                             code=project_request_scope.WORKSPACE_REQUIRED_CODE)
     if scope.workspace is not None and key not in THREADED_ROUTES:
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_ test_with_the_seam_on_a_request_naming_no_workspace_reaches_no_deployment_thread _
voc-datalake/lambda/api/test/test_comment_routes_workspace.py:307: in test_with_the_seam_on_a_request_naming_no_workspace_reaches_no_deployment_thread
    assert (status, answer.get('code')) == (409, 'workspace_required'), name
E   AssertionError: list
E   assert (200, None) == (409, 'workspace_required')
E     
E     At index 0 diff: 200 != 409
E     Use -v to get more diff
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"lambda_handler:6104","message":"Returning response","timestamp":"2026-12-06 12:00:00,657+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='247767727239056'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='247767727237712'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='247767727237040'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='247767727240736'>","status_code":200,"workspace_id":"DEPLOYMENT"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-06 12:00:00,658+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='247767727239056'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='247767727237040'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='247767727240736'>","cpu_ms":10.2,"wall_ms":10.2,"cpu_pct_of_allocation":690.9,"workspace_id":"DEPLOYMENT"}
{"_aws":{"Timestamp":1796558400658,"CloudWatchMetrics":[{"Namespace":"VoC","Dimensions":[["function_name","service"]],"Metrics":[{"Name":"ColdStart","Unit":"Count"}]}]},"function_name":"<MagicMock name='mock.lambda_context.function_name' id='247767727239056'>","service":"test-voc-api","ColdStart":[1.0]}
------------------------------ Captured log call -------------------------------
INFO     test-voc-api:projects_handler.py:6104 Returning response
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_comment_routes_workspace.py::test_with_the_seam_on_a_request_naming_no_workspace_reaches_no_deployment_thread
============================== 1 failed in 0.75s ===============================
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

voc-datalake/lambda/api/test/test_comment_routes_workspace.py .          [100%]

============================== 1 passed in 0.73s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_comment_routes_workspace.py .          [100%]

============================== 1 passed in 0.72s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_comment_routes_workspace.py .          [100%]

============================== 1 passed in 0.74s ===============================
```

## Reasons

- **Tests the item.** With the seam on a request naming no workspace reaches no deployment thread.
- **Real path.** The real handler or route (`projects_handler`, `workspaces_handler`, the born row's custom resource) over the suites' moto worlds and stubbed clients; nothing of the rule under test mocked.
- **Not a tautology.** The expected statuses, codes, rows and outcomes are the test's literals, not values computed by the code under test.
- **Fails on the break.** With the break (with the switch on, a request that names no workspace is served the deployment's rows (no 409)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/227 on voc-lead's carry of voc-mp-e's S12a-2a, S12a-2b and M0c (at 1af767042, tree 18d7918d), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/231 on voc-lead's train (7.320.00 to 7.337.01 and its landing fixes, at 3a35cad73): a file it reads changed on the train, which moved its digest. The Break, Red and Green above are this run's, the break the earlier verdict's own, applied to the file as it is now.
- **Re-recorded** by voc-eval3/1: Re-recorded at train 7's frozen f7af9095d (voc-mp-g's S7 series, 7.351.00 to 7.359.00, and its landing fixes moved this test's digest): the verdict's own break replayed on today's code, red at its assertion, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 16's frozen sha (43aa2230c): the entry moved with the S7 stack's and the landing fixes' edits to its test file or the files it reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
