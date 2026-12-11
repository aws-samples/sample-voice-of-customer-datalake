---
item: 7.470.00
test: voc-datalake/lambda/api/test/test_agents_workspace.py::TestRunsInTheEngineeringScopesWorkspace::test_a_run_whose_owner_left_the_workspace_starts_nothing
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_agents_workspace.py::TestRunsInTheEngineeringScopesWorkspace::test_a_run_whose_owner_left_the_workspace_starts_nothing
```

## Break

(Refitted to the code as it is now, the same rule: a Run now whose owner left the workspace writes its run (the owner check moved after the start), so the 409 OWNER_LEFT comes only after the run's rows are written.) In `voc-datalake/lambda/api/agents_handler.py`, `if not isinstance(owner, str) or not owner or not is_current_member(context.ws, owner):` became `if False:  # voc-eval3 break`. In my scratch tree at train 29's frozen sha (e1b8b3850, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/api/agents_handler.py b/voc-datalake/lambda/api/agents_handler.py
index 71ebe1e65..09d98d8b0 100644
--- a/voc-datalake/lambda/api/agents_handler.py
+++ b/voc-datalake/lambda/api/agents_handler.py
@@ -751,7 +751,7 @@ def run_agent(agent_id: str):
     _refuse_ownerless_run(agent)
     if store.is_engineering_agent(agent):
         return _run_engineering_agent(table, agent, caller)
-    _start_checks(agent, context)
+    # voc-eval3 break: the owner check moved after the start
     workflow = _find_workflow(agent.get('workflow_id') or workflow_schema.DEFAULT_WORKFLOW_ID, context=context)
     if workflow is None:
         raise ConflictError("The agent's workflow no longer exists; choose another workflow")
@@ -762,6 +762,7 @@ def run_agent(agent_id: str):
     ), now=now)
     if run is None:
         raise _run_refused(agent_id, RUN_IN_PROGRESS, context=context)
+    _start_checks(agent, context)  # voc-eval3 break: an owner who left refused only after the run is written
     run = store.launch_run(table, run, now=now)
     logger.info('Agent run started', extra={'agent_id': agent_id, 'run_id': run['run_id'], 'trigger': 'manual'})
     return _json(202, {'run': store.run_view(run)})
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_ TestRunsInTheEngineeringScopesWorkspace.test_a_run_whose_owner_left_the_workspace_starts_nothing _
voc-datalake/lambda/api/test/test_agents_workspace.py:284: in test_a_run_whose_owner_left_the_workspace_starts_nothing
    assert _rows(env) == before
E   AssertionError: assert [{'pk': 'WS#w...b', ...}, ...] == [{'pk': 'WS#w...al('1'), ...}]
E     
E     At index 0 diff: {'pk': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#AGENT#ag_b39506deabaf', 'sk': 'META', 'gsi1pk': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#AGENTS', 'gsi1sk': 'Shipping crew', 'agent_id': 'ag_b39506deabaf', 'name': 'Shipping crew', 'description': 'Late parcels', 'enabled': False, 'owner_sub': 'sub-wendy', 'scope': {'all': False, 'categories': ['shipping'], 'subcategories': []}, 'instructions': '', 'personas': {'fixed': [], 'allow_generate': True}, 'triggers': [{'kind': 'new_reviews', 'min_new': Decimal('2'), 'cooldown_hours': Decimal('12')}], 'models': {'orchestrator': ...
E     
E     ...Full output truncated, use '-vv' to show
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"create_agent:603","message":"Agent created","timestamp":"2026-12-11 12:00:00,548+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='261953357671328'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='261953357671664'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='261953357672000'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='261953357672336'>","agent_id":"ag_b39506deabaf","workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-11 12:00:00,549+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='261953357671328'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='261953357672000'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='261953357672336'>","cpu_ms":14.1,"wall_ms":14.1,"cpu_pct_of_allocation":691.0,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"_aws":{"Timestamp":1796990400549,"CloudWatchMetrics":[{"Namespace":"VoC","Dimensions":[["function_name","service"]],"Metrics":[{"Name":"ColdStart","Unit":"Count"}]}]},"function_name":"<MagicMock name='mock.lambda_context.function_name' id='261953357671328'>","service":"test-voc-api","ColdStart":[1.0]}
{"level":"INFO","location":"answer:486","message":"Conflict error: this agent's runs act as its owner, who is no longer a member of this workspace: choose another owner on the agent first","timestamp":"2026-12-11 12:00:00,570+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='261953357671328'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='261953357671664'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='261953357672000'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='261953357672336'>","workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-11 12:00:00,570+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='261953357671328'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='261953357672000'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='261953357672336'>","cpu_ms":15.8,"wall_ms":15.8,"cpu_pct_of_allocation":691.0,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
------------------------------ Captured log call -------------------------------
INFO     test-voc-api:agents_handler.py:603 Agent created
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
ERROR    aws_lambda_powertools.tracing.tracer:tracer.py:720 Exception received from 'agents_handler.run_agent' method
Traceback (most recent call last):
    response = method(*args, **kwargs)
  File "<scratch>/voc-datalake/lambda/api/agents_handler.py", line 765, in run_agent
    _start_checks(agent, context)  # voc-eval3 break: an owner who left refused only after the run is written
    ~~~~~~~~~~~~~^^^^^^^^^^^^^^^^
  File "<scratch>/voc-datalake/lambda/api/agents_handler.py", line 296, in _start_checks
    raise ConflictError(OWNER_LEFT, code=OWNER_LEFT_CODE)
shared.exceptions.ConflictError: this agent's runs act as its owner, who is no longer a member of this workspace: choose another owner on the agent first
INFO     test-voc-api:api.py:486 Conflict error: this agent's runs act as its owner, who is no longer a member of this workspace: choose another owner on the agent first
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_agents_workspace.py::TestRunsInTheEngineeringScopesWorkspace::test_a_run_whose_owner_left_the_workspace_starts_nothing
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

============================== 1 passed in 0.65s ===============================
```

## Reasons

`test_a_run_whose_owner_left_the_workspace_starts_nothing`: as its name says. Real path: the agents' run store, the Agents API through its handler, the conductor's and the runtime's scope gates, over moto's tables (Step Functions a stand-in); nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 15:2x (12-08) line in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: train 32's frozen sha (07e3d7e4e, nothing staged): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 35's frozen sha (033a5de5f) with voc-lead's landing fix staged (tree 44e0391e): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): the replayed Break crashed before the test's own assertion (voc-lead 07:46); the test unchanged, its Break refitted by hand to the same rule, red at its own assertion, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
