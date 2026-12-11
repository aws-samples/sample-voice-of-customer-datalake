---
item: 7.519.00
test: voc-datalake/lambda/api/test/test_workspaces_delete_routes.py::test_a_stopped_delete_of_the_workspace_the_mark_names_does_not_resume
digest: adad282470501ae9919712d24ff1f7584c7e9075137135eb33812793852d4955
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-j/author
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

3h-M4: a hard delete of the workspace M3-4's mark names is refused until M4's cleanup has ended (voc-mp-d's 7.509.00 follow-up, its 16:40 notes).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_workspaces_delete_routes.py::test_a_stopped_delete_of_the_workspace_the_mark_names_does_not_resume
```

## Break

In `voc-datalake/lambda/shared/workspace_deletes.py`, `refuse_marked_default(workspaces, scope.ws)` became `pass  # voc-eval3 break`. In my scratch tree at train 37's landing commit (16f6402a9, voc-mp-work's HEAD: the frozen a4ac625fb with voc-lead's landing fix); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/workspace_deletes.py b/voc-datalake/lambda/shared/workspace_deletes.py
--- a/voc-datalake/lambda/shared/workspace_deletes.py
+++ b/voc-datalake/lambda/shared/workspace_deletes.py
@@ -925,7 +925,7 @@
     finished. The resume is recorded on the row (``resumes``) and in a ``resumed`` platform audit row first."""
     row = _platform_job(workspaces, ws)
     scope = stored_scope(row)
-    refuse_marked_default(workspaces, scope.ws)
+    pass  # voc-eval3 break
     # A finished job, or one still moving, first: its answer is NOT_RESUMABLE whatever its resume count.
     stopped = row.get('status') == FAILED or progress_stalled(row, now, _UNFINISHED, 'requested_at')
     if not stopped:
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
____ test_a_stopped_delete_of_the_workspace_the_mark_names_does_not_resume _____
voc-datalake/lambda/api/test/test_workspaces_delete_routes.py:306: in test_a_stopped_delete_of_the_workspace_the_mark_names_does_not_resume
    assert _call(world, lambda_context, path=RESUME, claims=PAT, ws=None) == MARKED_KEPT
E   AssertionError: assert (200, {'delet...jects', ...}}) == (409, {'succe...tform admin'})
E     
E     At index 0 diff: 200 != 409
E     Use -v to get more diff
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"request_delete:404","message":"Workspace delete requested","timestamp":"2026-12-11 12:00:00,541+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='259097638940560'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='259097638940896'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='259097638941232'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='259097638941568'>","workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-11 12:00:00,544+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='259097638940560'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='259097638941232'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='259097638941568'>","cpu_ms":18.0,"wall_ms":18.0,"cpu_pct_of_allocation":691.0,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"_aws":{"Timestamp":1796990400544,"CloudWatchMetrics":[{"Namespace":"VoC","Dimensions":[["function_name","service"]],"Metrics":[{"Name":"ColdStart","Unit":"Count"}]}]},"function_name":"<MagicMock name='mock.lambda_context.function_name' id='259097638940560'>","service":"test-voc-api","ColdStart":[1.0]}
{"level":"INFO","location":"resume_delete:997","message":"Workspace delete resumed","timestamp":"2026-12-11 12:00:00,598+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='259097638940560'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='259097638940896'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='259097638941232'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='259097638941568'>","workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-11 12:00:00,598+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='259097638940560'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='259097638941232'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='259097638941568'>","cpu_ms":49.9,"wall_ms":49.9,"cpu_pct_of_allocation":691.0,"workspace_id":"UNATTRIBUTED"}
------------------------------ Captured log call -------------------------------
INFO     test-voc-api:workspace_deletes.py:404 Workspace delete requested
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
INFO     test-voc-api:workspace_deletes.py:997 Workspace delete resumed
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_workspaces_delete_routes.py::test_a_stopped_delete_of_the_workspace_the_mark_names_does_not_resume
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

voc-datalake/lambda/api/test/test_workspaces_delete_routes.py .          [100%]

============================== 1 passed in 0.65s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_workspaces_delete_routes.py .          [100%]

============================== 1 passed in 0.64s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_workspaces_delete_routes.py .          [100%]

============================== 1 passed in 0.64s ===============================
```

## Reasons

`test_a_stopped_delete_of_the_workspace_the_mark_names_does_not_resume`: as its name says. Real path: the workspace delete's routes through the API's handler (shared/workspace_deletes.py and the strict mark reader) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by me on voc-mp-j's rebuild (0d455117b, voc-lead.md 16:5x), its breaks run again here on the landing tree.
- **Re-recorded** by voc-eval3/1: Moved at train 47's carry (688a5a0a4, voc-lead's carry log): not carried by m3-2-freeze; replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
