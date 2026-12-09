---
item: 7.470.00
test: voc-datalake/lambda/api/test/test_agents_workspace.py::TestRunsInTheEngineeringScopesWorkspace::test_a_second_run_now_there_is_refused_as_busy_read_in_its_own_keys
digest: 7f549381e499d79b1b2fee958dc93e278b89e89686f724ce1d455d23b8cc9bef
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-l/author
sha: 07e3d7e4e7f261809d503767955457a370dd4239
tree: dac327d677bc536736b42a70f0c6da6edd83d7b7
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_agents_workspace.py::TestRunsInTheEngineeringScopesWorkspace::test_a_second_run_now_there_is_refused_as_busy_read_in_its_own_keys
```

## Break

In `voc-datalake/lambda/api/agents_handler.py`, `raise _run_refused(agent_id, RUN_IN_PROGRESS, context=context)` became `raise _run_refused(agent_id, RUN_IN_PROGRESS)  # voc-eval3 break`. In my scratch tree at train 29's frozen sha (e1b8b3850, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/api/agents_handler.py b/voc-datalake/lambda/api/agents_handler.py
index a0c77caec..76a0bb76d 100644
--- a/voc-datalake/lambda/api/agents_handler.py
+++ b/voc-datalake/lambda/api/agents_handler.py
@@ -747,7 +747,7 @@ def run_agent(agent_id: str):
         workflow_revision=store.plain(workflow.get('revision')) or 1, workspace=_scope(context),
     ), now=now)
     if run is None:
-        raise _run_refused(agent_id, RUN_IN_PROGRESS, context=context)
+        raise _run_refused(agent_id, RUN_IN_PROGRESS)  # voc-eval3 break
     run = store.launch_run(table, run, now=now)
     logger.info('Agent run started', extra={'agent_id': agent_id, 'run_id': run['run_id'], 'trigger': 'manual'})
     return _json(202, {'run': store.run_view(run)})
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_ TestRunsInTheEngineeringScopesWorkspace.test_a_second_run_now_there_is_refused_as_busy_read_in_its_own_keys _
voc-datalake/lambda/api/test/test_agents_workspace.py:245: in test_a_second_run_now_there_is_refused_as_busy_read_in_its_own_keys
    assert (first, status, answer['error']) == (202, 409, agents_handler.RUN_IN_PROGRESS)
E   AssertionError: assert (202, 404, 'Agent not found') == (202, 409, 'T... in progress')
E     
E     At index 1 diff: 404 != 409
E     Use -v to get more diff
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"create_agent:603","message":"Agent created","timestamp":"2026-12-09 12:00:00,549+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='269464518729008'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='269464518729344'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='269464518729680'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='269464518730016'>","agent_id":"ag_33f87636637c","workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-09 12:00:00,550+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='269464518729008'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='269464518729680'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='269464518730016'>","cpu_ms":14.3,"wall_ms":14.3,"cpu_pct_of_allocation":690.9,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"_aws":{"Timestamp":1796817600550,"CloudWatchMetrics":[{"Namespace":"VoC","Dimensions":[["function_name","service"]],"Metrics":[{"Name":"ColdStart","Unit":"Count"}]}]},"function_name":"<MagicMock name='mock.lambda_context.function_name' id='269464518729008'>","service":"test-voc-api","ColdStart":[1.0]}
{"level":"INFO","location":"run_agent:764","message":"Agent run started","timestamp":"2026-12-09 12:00:00,571+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='269464518729008'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='269464518729344'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='269464518729680'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='269464518730016'>","agent_id":"ag_33f87636637c","run_id":"ar_01a25aacc0307162141b","trigger":"manual","workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-09 12:00:00,571+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='269464518729008'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='269464518729680'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='269464518730016'>","cpu_ms":20.6,"wall_ms":20.6,"cpu_pct_of_allocation":691.0,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"start_run:1385","message":"Agent run not started","timestamp":"2026-12-09 12:00:00,586+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='269464518729008'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='269464518729344'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='269464518729680'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='269464518730016'>","agent_id":"ag_33f87636637c","reasons":["ConditionalCheckFailed",null,null],"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"answer:442","message":"Not found: Agent not found","timestamp":"2026-12-09 12:00:00,588+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='269464518729008'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='269464518729344'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='269464518729680'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='269464518730016'>","workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-09 12:00:00,589+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='269464518729008'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='269464518729680'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='269464518730016'>","cpu_ms":17.4,"wall_ms":17.4,"cpu_pct_of_allocation":690.9,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
------------------------------ Captured log call -------------------------------
INFO     test-voc-api:agents_handler.py:603 Agent created
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
INFO     test-voc-api:agents_handler.py:764 Agent run started
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
INFO     test-voc-api:agents_store.py:1385 Agent run not started
ERROR    aws_lambda_powertools.tracing.tracer:tracer.py:720 Exception received from 'agents_handler.run_agent' method
Traceback (most recent call last):
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/tracing/tracer.py", line 712, in decorate
    response = method(*args, **kwargs)
  File "<scratch>/voc-datalake/lambda/api/agents_handler.py", line 762, in run_agent
    raise _run_refused(agent_id, RUN_IN_PROGRESS)  # voc-eval3 break
          ~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<scratch>/voc-datalake/lambda/api/agents_handler.py", line 519, in _run_refused
    if not _stored_agent(agent_id, context=context).get('owner_sub'):
           ~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<scratch>/voc-datalake/lambda/api/agents_handler.py", line 333, in _stored_agent
    raise NotFoundError(AGENT_NOT_FOUND)
shared.exceptions.NotFoundError: Agent not found
INFO     test-voc-api:api.py:442 Not found: Agent not found
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_agents_workspace.py::TestRunsInTheEngineeringScopesWorkspace::test_a_second_run_now_there_is_refused_as_busy_read_in_its_own_keys
============================== 1 failed in 0.74s ===============================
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

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_agents_workspace.py .                  [100%]

============================== 1 passed in 0.68s ===============================
```

## Reasons

The run lock's refusal reads the agent again (7.462.00 ``_run_refused``) in the run's workspace: the busy 409, never the 404 of the deployment's rows, where the agent is not. Real path: the agents' run store, the Agents API through its handler, the conductor's and the runtime's scope gates, over moto's tables (Step Functions a stand-in); nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 15:2x (12-08) line in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: train 32's frozen sha (07e3d7e4e, nothing staged): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
