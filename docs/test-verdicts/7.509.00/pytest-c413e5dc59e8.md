---
item: 7.509.00
test: voc-datalake/lambda/api/test/test_workspaces_delete_routes.py::test_the_engineering_scopes_workspace_is_deleted_like_any_other
digest: adad282470501ae9919712d24ff1f7584c7e9075137135eb33812793852d4955
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-d/author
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

The engineering agents per workspace, 3g3-c Option A, part 4: the engineering scope's workspace (default's) is deleted, exported and erased with its engineering data.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_workspaces_delete_routes.py::test_the_engineering_scopes_workspace_is_deleted_like_any_other
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 36's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at ec9a1890a.

## Break

(Refitted to the code as it is now, the same rule: the request's lock-taking moved into `_take_job_locks` (M4); the break's two lines go in at the same place, right after `ws = context.ws`.) Put part 3's 409 back on the delete route: request_delete raises ConflictError when the workspace is the module's ENGINEERING_SCOPE (read from the module globals, the name the test patches).

```diff
diff --git a/voc-datalake/lambda/shared/workspace_deletes.py b/voc-datalake/lambda/shared/workspace_deletes.py
index 7443d595b..3e9122c75 100644
--- a/voc-datalake/lambda/shared/workspace_deletes.py
+++ b/voc-datalake/lambda/shared/workspace_deletes.py
@@ -370,6 +370,8 @@ def request_delete(workspaces: Any, jobs: WorkspaceTable, context: WorkspaceCont
     if request.confirm_slug != context.slug or not context.slug:
         raise ValidationError(SLUG_MISMATCH)
     ws = context.ws
+    if ws == globals().get('ENGINEERING_SCOPE'):  # voc-eval break
+        raise ConflictError('This workspace cannot be deleted yet (3g3-c part 4)')  # voc-eval break
     taken = _take_job_locks(jobs, ws, now)
     at = now.isoformat()
     # A cancelled delete's row is replaced: its counters' rebuild marker carries over until the operator clears it.
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_______ test_the_engineering_scopes_workspace_is_deleted_like_any_other ________
voc-datalake/lambda/api/test/test_workspaces_delete_routes.py:244: in test_the_engineering_scopes_workspace_is_deleted_like_any_other
    assert _call(world, lambda_context)[0] == 202
E   assert 409 == 202
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"answer:486","message":"Conflict error: This workspace cannot be deleted yet (3g3-c part 4)","timestamp":"2026-12-11 12:00:00,509+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='266752666906512'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='266752666906848'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='266752666907184'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='266752666907520'>","workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-11 12:00:00,510+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='266752666906512'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='266752666907184'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='266752666907520'>","cpu_ms":6.2,"wall_ms":6.2,"cpu_pct_of_allocation":690.9,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"_aws":{"Timestamp":1796990400510,"CloudWatchMetrics":[{"Namespace":"VoC","Dimensions":[["function_name","service"]],"Metrics":[{"Name":"ColdStart","Unit":"Count"}]}]},"function_name":"<MagicMock name='mock.lambda_context.function_name' id='266752666906512'>","service":"test-voc-api","ColdStart":[1.0]}
------------------------------ Captured log call -------------------------------
INFO     test-voc-api:api.py:486 Conflict error: This workspace cannot be deleted yet (3g3-c part 4)
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_workspaces_delete_routes.py::test_the_engineering_scopes_workspace_is_deleted_like_any_other
============================== 1 failed in 0.66s ===============================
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

============================== 1 passed in 0.63s ===============================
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

- **Tests the item.** The engineering scopes workspace is deleted like any other.
- **Real path.** The real workspace delete's sweeps, export and the retention worker's engineering phases (lambda/jobs/workspace_delete, workspace_export, retention; lambda/api's delete routes) against moto; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (put part 3's 409 back on the delete route: request_delete raises ConflictError when the workspace is the module's ENGINEERING_SCOPE (read from the module globals, the name the test patches)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 36 as 7.509.00 (at ec9a1890a, tree cb4199ab), the first record of this test. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 37's landing commit (16f6402a9): M4 (7.518.00) and the landing fix changed shared/workspace_deletes.py; the test unchanged, its Break refitted by hand to the same rule; taken for voc-eval (voc-lead's 19:0x: train 37's moved entries are voc-eval3's). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47's carry (688a5a0a4, voc-lead's carry log): not carried by m3-2-freeze; replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
