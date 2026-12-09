---
item: 7.471.00
test: voc-datalake/lambda/api/test/test_agents_workspace.py::TestRunsInTheEngineeringScopesWorkspace::test_it_is_turned_on_there_the_heartbeat_waking_it
digest: 624fe6e6f2eb384c0a4d722ee19f1ee05d176eab1350b6c4f5c940107ab773e8
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-l/author
sha: 033a5de5f23453198658b1a67e68c0927a683bc3
tree: 44e0391e5d52fc5e99aaeffcb57b573e9ba9d5f9
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3g3-r2b: the agents' heartbeat wakes default's agents in default's workspace (on 7.470.00, r2a).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_agents_workspace.py::TestRunsInTheEngineeringScopesWorkspace::test_it_is_turned_on_there_the_heartbeat_waking_it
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
_ TestRunsInTheEngineeringScopesWorkspace.test_it_is_turned_on_there_the_heartbeat_waking_it _
voc-datalake/lambda/api/test/test_agents_workspace.py:237: in test_it_is_turned_on_there_the_heartbeat_waking_it
    assert (status, answer['agent']['enabled']) == (200, True)
                    ^^^^^^^^^^^^^^^
E   KeyError: 'agent'
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"create_agent:603","message":"Agent created","timestamp":"2026-12-09 12:00:00,537+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='255939874626528'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='255939874626864'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='255939874627200'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='255939874627536'>","agent_id":"ag_72e3877e856a","workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-09 12:00:00,538+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='255939874626528'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='255939874627200'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='255939874627536'>","cpu_ms":14.3,"wall_ms":14.3,"cpu_pct_of_allocation":691.0,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"_aws":{"Timestamp":1796817600539,"CloudWatchMetrics":[{"Namespace":"VoC","Dimensions":[["function_name","service"]],"Metrics":[{"Name":"ColdStart","Unit":"Count"}]}]},"function_name":"<MagicMock name='mock.lambda_context.function_name' id='255939874626528'>","service":"test-voc-api","ColdStart":[1.0]}
{"level":"INFO","location":"answer:442","message":"Conflict error: an automation inside a workspace is kept and edited here, and is not turned on or run yet: runs inside a workspace come with a later release","timestamp":"2026-12-09 12:00:00,545+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='255939874626528'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='255939874626864'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='255939874627200'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='255939874627536'>","workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-09 12:00:00,546+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='255939874626528'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='255939874627200'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='255939874627536'>","cpu_ms":6.8,"wall_ms":6.8,"cpu_pct_of_allocation":690.9,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
------------------------------ Captured log call -------------------------------
INFO     test-voc-api:agents_handler.py:603 Agent created
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
ERROR    aws_lambda_powertools.tracing.tracer:tracer.py:720 Exception received from 'agents_handler.enable_agent' method
Traceback (most recent call last):
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/tracing/tracer.py", line 712, in decorate
    response = method(*args, **kwargs)
  File "<scratch>/voc-datalake/lambda/api/agents_handler.py", line 718, in enable_agent
    return _set_enabled(agent_id, True)
  File "<scratch>/voc-datalake/lambda/api/agents_handler.py", line 680, in _set_enabled
    _refuse_runs_in_workspace(context)
    ~~~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^
  File "<scratch>/voc-datalake/lambda/api/agents_handler.py", line 269, in _refuse_runs_in_workspace
    raise ConflictError(RUNS_NOT_IN_WORKSPACE, code=RUNS_NOT_IN_WORKSPACE_CODE)
shared.exceptions.ConflictError: an automation inside a workspace is kept and edited here, and is not turned on or run yet: runs inside a workspace come with a later release
INFO     test-voc-api:api.py:442 Conflict error: an automation inside a workspace is kept and edited here, and is not turned on or run yet: runs inside a workspace come with a later release
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_agents_workspace.py::TestRunsInTheEngineeringScopesWorkspace::test_it_is_turned_on_there_the_heartbeat_waking_it
============================== 1 failed in 0.68s ===============================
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

============================== 1 passed in 0.65s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_agents_workspace.py .                  [100%]

============================== 1 passed in 0.66s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_agents_workspace.py .                  [100%]

============================== 1 passed in 0.66s ===============================
```

## Reasons

3g3-r2b: the heartbeat wakes default's agents in default's workspace, so an agent there may be turned on. Real path: the agents' heartbeat's own tick (agents/heartbeat/handler.py) over moto's tables, the membership read a stand-in where the test says; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (10 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 15:2x (12-08) line in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: train 32's frozen sha (07e3d7e4e, nothing staged): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 35's frozen sha (033a5de5f) with voc-lead's landing fix staged (tree 44e0391e): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
