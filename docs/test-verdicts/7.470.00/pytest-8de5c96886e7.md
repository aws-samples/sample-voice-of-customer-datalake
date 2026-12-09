---
item: 7.470.00
test: voc-datalake/lambda/api/test/test_agents_workspace.py::TestRunsInTheEngineeringScopesWorkspace::test_run_now_starts_a_run_in_the_workspaces_own_keys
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

3g3-r2a: a run of default's agent in default's workspace, started, cancelled and decided by a person (the Mac's 22:08: 3g3-r in the one-scope shape).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_agents_workspace.py::TestRunsInTheEngineeringScopesWorkspace::test_run_now_starts_a_run_in_the_workspaces_own_keys
```

## Break

In `voc-datalake/lambda/api/agents_handler.py`, `workflow_revision=store.plain(workflow.get('revision')) or 1, workspace=_scope(context),` became `workflow_revision=store.plain(workflow.get('revision')) or 1, workspace=None,  # voc-eval3 break`. In my scratch tree at train 29's frozen sha (e1b8b3850, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/api/agents_handler.py b/voc-datalake/lambda/api/agents_handler.py
index a0c77caec..b2208732c 100644
--- a/voc-datalake/lambda/api/agents_handler.py
+++ b/voc-datalake/lambda/api/agents_handler.py
@@ -744,7 +744,7 @@ def run_agent(agent_id: str):
     now = store.utc_now()
     run = store.start_run(table, agent, store.RunStart(
         trigger=store.TRIGGER_MANUAL, requested_by=caller.subject,
-        workflow_revision=store.plain(workflow.get('revision')) or 1, workspace=_scope(context),
+        workflow_revision=store.plain(workflow.get('revision')) or 1, workspace=None,  # voc-eval3 break
     ), now=now)
     if run is None:
         raise _run_refused(agent_id, RUN_IN_PROGRESS, context=context)
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_ TestRunsInTheEngineeringScopesWorkspace.test_run_now_starts_a_run_in_the_workspaces_own_keys _
voc-datalake/lambda/api/test/test_agents_workspace.py:221: in test_run_now_starts_a_run_in_the_workspaces_own_keys
    assert status == 202, answer
E   AssertionError: {'success': False, 'error': 'This agent already has a run in progress'}
E   assert 409 == 202
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"create_agent:603","message":"Agent created","timestamp":"2026-12-09 12:00:00,517+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='253345099373872'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='253345099374208'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='253345099374544'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='253345099374880'>","agent_id":"ag_b58fee296eee","workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-09 12:00:00,518+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='253345099373872'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='253345099374544'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='253345099374880'>","cpu_ms":13.6,"wall_ms":13.6,"cpu_pct_of_allocation":691.0,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"_aws":{"Timestamp":1796817600518,"CloudWatchMetrics":[{"Namespace":"VoC","Dimensions":[["function_name","service"]],"Metrics":[{"Name":"ColdStart","Unit":"Count"}]}]},"function_name":"<MagicMock name='mock.lambda_context.function_name' id='253345099373872'>","service":"test-voc-api","ColdStart":[1.0]}
{"level":"INFO","location":"start_run:1385","message":"Agent run not started","timestamp":"2026-12-09 12:00:00,532+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='253345099373872'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='253345099374208'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='253345099374544'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='253345099374880'>","agent_id":"ag_b58fee296eee","reasons":["ConditionalCheckFailed",null],"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"answer:442","message":"Conflict error: This agent already has a run in progress","timestamp":"2026-12-09 12:00:00,536+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='253345099373872'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='253345099374208'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='253345099374544'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='253345099374880'>","workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-09 12:00:00,536+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='253345099373872'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='253345099374544'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='253345099374880'>","cpu_ms":17.8,"wall_ms":17.8,"cpu_pct_of_allocation":691.0,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
------------------------------ Captured log call -------------------------------
INFO     test-voc-api:agents_handler.py:603 Agent created
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
INFO     test-voc-api:agents_store.py:1385 Agent run not started
ERROR    aws_lambda_powertools.tracing.tracer:tracer.py:720 Exception received from 'agents_handler.run_agent' method
Traceback (most recent call last):
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/tracing/tracer.py", line 712, in decorate
    response = method(*args, **kwargs)
  File "<scratch>/voc-datalake/lambda/api/agents_handler.py", line 764, in run_agent
    raise _run_refused(agent_id, RUN_IN_PROGRESS, context=context)
shared.exceptions.ConflictError: This agent already has a run in progress
INFO     test-voc-api:api.py:442 Conflict error: This agent already has a run in progress
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_agents_workspace.py::TestRunsInTheEngineeringScopesWorkspace::test_run_now_starts_a_run_in_the_workspaces_own_keys
============================== 1 failed in 0.67s ===============================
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

============================== 1 passed in 0.64s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_agents_workspace.py .                  [100%]

============================== 1 passed in 0.63s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_agents_workspace.py .                  [100%]

============================== 1 passed in 0.63s ===============================
```

## Reasons

`test_run_now_starts_a_run_in_the_workspaces_own_keys`: as its name says. Real path: the agents' run store, the Agents API through its handler, the conductor's and the runtime's scope gates, over moto's tables (Step Functions a stand-in); nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 15:2x (12-08) line in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: train 32's frozen sha (07e3d7e4e, nothing staged): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 35's frozen sha (033a5de5f) with voc-lead's landing fix staged (tree 44e0391e): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
