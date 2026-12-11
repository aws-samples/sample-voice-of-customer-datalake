---
item: 7.470.00
test: voc-datalake/lambda/api/test/test_agents_workspace.py::TestRunsInTheEngineeringScopesWorkspace::test_its_run_is_cancelled_in_its_own_keys
digest: 70d4d2b188dd02549856d4e19fea159a2563742f705a6eadbf4a9a53e0376176
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-l/author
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

3g3-r2a: a run of default's agent in default's workspace, started, cancelled and decided by a person (the Mac's 22:08: 3g3-r in the one-scope shape).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_agents_workspace.py::TestRunsInTheEngineeringScopesWorkspace::test_its_run_is_cancelled_in_its_own_keys
```

## Break

In `voc-datalake/lambda/api/agents_handler.py`, `if context is not None and not runs_in(scope_of(context)):` became `if context is not None:  # voc-eval3 break`. In my scratch tree at train 29's frozen sha (e1b8b3850, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/api/agents_handler.py b/voc-datalake/lambda/api/agents_handler.py
index a0c77caec..7237b6875 100644
--- a/voc-datalake/lambda/api/agents_handler.py
+++ b/voc-datalake/lambda/api/agents_handler.py
@@ -265,7 +265,7 @@ def _admin(caller: Caller, context: WorkspaceContext | None) -> bool:
 def _refuse_runs_in_workspace(context: WorkspaceContext | None) -> None:
     """409 in a workspace for anything that would turn an agent on or touch a run (before any write), but the one
     workspace a run may be in (shared/agent_runs_scope.py ``runs_in``, 3g3-r2a: default's, the engineering scope)."""
-    if context is not None and not runs_in(scope_of(context)):
+    if context is not None:  # voc-eval3 break
         raise ConflictError(RUNS_NOT_IN_WORKSPACE, code=RUNS_NOT_IN_WORKSPACE_CODE)
 
 
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_ TestRunsInTheEngineeringScopesWorkspace.test_its_run_is_cancelled_in_its_own_keys _
voc-datalake/lambda/api/test/test_agents_workspace.py:293: in test_its_run_is_cancelled_in_its_own_keys
    assert status == 200
E   assert 409 == 200
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"create_agent:603","message":"Agent created","timestamp":"2026-12-11 12:00:00,586+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='267954977532832'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='267954977533168'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='267954977533504'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='267954977533840'>","agent_id":"ag_d2557f69644d","workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-11 12:00:00,587+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='267954977532832'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='267954977533504'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='267954977533840'>","cpu_ms":15.2,"wall_ms":15.2,"cpu_pct_of_allocation":690.6,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"_aws":{"Timestamp":1796990400587,"CloudWatchMetrics":[{"Namespace":"VoC","Dimensions":[["function_name","service"]],"Metrics":[{"Name":"ColdStart","Unit":"Count"}]}]},"function_name":"<MagicMock name='mock.lambda_context.function_name' id='267954977532832'>","service":"test-voc-api","ColdStart":[1.0]}
{"level":"INFO","location":"answer:486","message":"Conflict error: an automation inside a workspace is kept and edited here, and is not turned on or run yet: runs inside a workspace come with a later release","timestamp":"2026-12-11 12:00:00,597+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='267954977532832'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='267954977533168'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='267954977533504'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='267954977533840'>","workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-11 12:00:00,597+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='267954977532832'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='267954977533504'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='267954977533840'>","cpu_ms":8.4,"wall_ms":8.4,"cpu_pct_of_allocation":691.0,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
------------------------------ Captured log call -------------------------------
INFO     test-voc-api:agents_handler.py:603 Agent created
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
ERROR    aws_lambda_powertools.tracing.tracer:tracer.py:720 Exception received from 'agents_handler.cancel_run' method
Traceback (most recent call last):
    response = method(*args, **kwargs)
  File "<scratch>/voc-datalake/lambda/api/agents_handler.py", line 935, in cancel_run
    _, run, context = _run_to_act_on(agent_id, run_id)
                      ~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^
  File "<scratch>/voc-datalake/lambda/api/agents_handler.py", line 925, in _run_to_act_on
    _refuse_runs_in_workspace(context)
    ~~~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^
  File "<scratch>/voc-datalake/lambda/api/agents_handler.py", line 269, in _refuse_runs_in_workspace
    raise ConflictError(RUNS_NOT_IN_WORKSPACE, code=RUNS_NOT_IN_WORKSPACE_CODE)
shared.exceptions.ConflictError: an automation inside a workspace is kept and edited here, and is not turned on or run yet: runs inside a workspace come with a later release
INFO     test-voc-api:api.py:486 Conflict error: an automation inside a workspace is kept and edited here, and is not turned on or run yet: runs inside a workspace come with a later release
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_agents_workspace.py::TestRunsInTheEngineeringScopesWorkspace::test_its_run_is_cancelled_in_its_own_keys
============================== 1 failed in 0.76s ===============================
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

voc-datalake/lambda/api/test/test_agents_workspace.py .                  [100%]

============================== 1 passed in 0.72s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_agents_workspace.py .                  [100%]

============================== 1 passed in 0.70s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_agents_workspace.py .                  [100%]

============================== 1 passed in 0.69s ===============================
```

## Reasons

`test_its_run_is_cancelled_in_its_own_keys`: as its name says. Real path: the agents' run store, the Agents API through its handler, the conductor's and the runtime's scope gates, over moto's tables (Step Functions a stand-in); nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (10 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 15:2x (12-08) line in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: train 32's frozen sha (07e3d7e4e, nothing staged): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 35's frozen sha (033a5de5f) with voc-lead's landing fix staged (tree 44e0391e): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
