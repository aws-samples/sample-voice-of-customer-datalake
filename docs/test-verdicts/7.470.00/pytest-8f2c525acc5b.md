---
item: 7.470.00
test: voc-datalake/lambda/api/test/test_agents_workspace.py::TestRunsInTheEngineeringScopesWorkspace::test_another_workspace_keeps_its_refusal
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_agents_workspace.py::TestRunsInTheEngineeringScopesWorkspace::test_another_workspace_keeps_its_refusal
```

## Break

(Refitted to the code as it is now, the same rule: a Run now in another workspace writes its run there (the workspace's refusal moved after the start), so the 409 runs_not_in_workspace comes only after the run's rows are written.) In `voc-datalake/lambda/api/agents_handler.py`, `if context is not None and not runs_in(scope_of(context)):` became `if False:  # voc-eval3 break`. In my scratch tree at train 29's frozen sha (e1b8b3850, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/api/agents_handler.py b/voc-datalake/lambda/api/agents_handler.py
index 71ebe1e65..97a69f2c1 100644
--- a/voc-datalake/lambda/api/agents_handler.py
+++ b/voc-datalake/lambda/api/agents_handler.py
@@ -742,8 +742,7 @@ def run_agent(agent_id: str):
     context = _agents_workspace(write=True)
     caller = _caller()
     _require_run_permission(caller, context)
-    agent = _stored_agent(agent_id, context=context)
-    _refuse_runs_in_workspace(context)
+    agent = _stored_agent(agent_id, context=context)  # voc-eval3 break: the workspace refusal moved after the start
     _refuse_engineering_in_workspace(agent, context)
     if not store.state_machine_arn():
         raise ConfigurationError('Agent runtime not configured')
@@ -762,6 +761,7 @@ def run_agent(agent_id: str):
     ), now=now)
     if run is None:
         raise _run_refused(agent_id, RUN_IN_PROGRESS, context=context)
+    _refuse_runs_in_workspace(context)  # voc-eval3 break: refused only after the run is written
     run = store.launch_run(table, run, now=now)
     logger.info('Agent run started', extra={'agent_id': agent_id, 'run_id': run['run_id'], 'trigger': 'manual'})
     return _json(202, {'run': store.run_view(run)})
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_ TestRunsInTheEngineeringScopesWorkspace.test_another_workspace_keeps_its_refusal _
voc-datalake/lambda/api/test/test_agents_workspace.py:372: in test_another_workspace_keeps_its_refusal
    assert _rows(env) == before
E   AssertionError: assert [{'pk': 'WS#w...1', ...}, ...] == [{'pk': 'WS#w...al('1'), ...}]
E     
E     At index 0 diff: {'pk': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9#AGENT#ag_70adf64e8f67', 'sk': 'META', 'gsi1pk': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9#AGENTS', 'gsi1sk': 'Shipping crew', 'agent_id': 'ag_70adf64e8f67', 'name': 'Shipping crew', 'description': 'Late parcels', 'enabled': False, 'owner_sub': 'sub-bea', 'scope': {'all': False, 'categories': ['shipping'], 'subcategories': []}, 'instructions': '', 'personas': {'fixed': [], 'allow_generate': True}, 'triggers': [{'kind': 'new_reviews', 'min_new': Decimal('2'), 'cooldown_hours': Decimal('12')}], 'models': {'orchestrator': No...
E     
E     ...Full output truncated, use '-vv' to show
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"create_agent:603","message":"Agent created","timestamp":"2026-12-11 12:00:00,547+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='247064212548512'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='247064212548848'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='247064212549184'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='247064212549520'>","agent_id":"ag_70adf64e8f67","workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-11 12:00:00,548+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='247064212548512'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='247064212549184'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='247064212549520'>","cpu_ms":14.3,"wall_ms":14.4,"cpu_pct_of_allocation":686.6,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9"}
{"_aws":{"Timestamp":1796990400548,"CloudWatchMetrics":[{"Namespace":"VoC","Dimensions":[["function_name","service"]],"Metrics":[{"Name":"ColdStart","Unit":"Count"}]}]},"function_name":"<MagicMock name='mock.lambda_context.function_name' id='247064212548512'>","service":"test-voc-api","ColdStart":[1.0]}
{"level":"INFO","location":"answer:486","message":"Conflict error: an automation inside a workspace is kept and edited here, and is not turned on or run yet: runs inside a workspace come with a later release","timestamp":"2026-12-11 12:00:00,570+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='247064212548512'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='247064212548848'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='247064212549184'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='247064212549520'>","workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-11 12:00:00,570+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='247064212548512'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='247064212549184'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='247064212549520'>","cpu_ms":17.4,"wall_ms":17.4,"cpu_pct_of_allocation":691.0,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9"}
------------------------------ Captured log call -------------------------------
INFO     test-voc-api:agents_handler.py:603 Agent created
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
ERROR    aws_lambda_powertools.tracing.tracer:tracer.py:720 Exception received from 'agents_handler.run_agent' method
Traceback (most recent call last):
    response = method(*args, **kwargs)
  File "<scratch>/voc-datalake/lambda/api/agents_handler.py", line 764, in run_agent
    _refuse_runs_in_workspace(context)  # voc-eval3 break: refused only after the run is written
    ~~~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^
  File "<scratch>/voc-datalake/lambda/api/agents_handler.py", line 269, in _refuse_runs_in_workspace
    raise ConflictError(RUNS_NOT_IN_WORKSPACE, code=RUNS_NOT_IN_WORKSPACE_CODE)
shared.exceptions.ConflictError: an automation inside a workspace is kept and edited here, and is not turned on or run yet: runs inside a workspace come with a later release
INFO     test-voc-api:api.py:486 Conflict error: an automation inside a workspace is kept and edited here, and is not turned on or run yet: runs inside a workspace come with a later release
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_agents_workspace.py::TestRunsInTheEngineeringScopesWorkspace::test_another_workspace_keeps_its_refusal
============================== 1 failed in 0.72s ===============================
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

============================== 1 passed in 0.67s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_agents_workspace.py .                  [100%]

============================== 1 passed in 0.67s ===============================
```

## Reasons

`test_another_workspace_keeps_its_refusal`: as its name says. Real path: the agents' run store, the Agents API through its handler, the conductor's and the runtime's scope gates, over moto's tables (Step Functions a stand-in); nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (5 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 15:2x (12-08) line in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: train 32's frozen sha (07e3d7e4e, nothing staged): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 35's frozen sha (033a5de5f) with voc-lead's landing fix staged (tree 44e0391e): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): the replayed Break crashed before the test's own assertion (voc-lead 07:46); the test unchanged, its Break refitted by hand to the same rule, red at its own assertion, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
