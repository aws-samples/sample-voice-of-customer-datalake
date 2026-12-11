---
item: 7.467.01
test: voc-datalake/lambda/api/test/test_agents_engineering_owner_codes.py::test_a_second_engineering_run_now_is_refused_as_busy
digest: c27397922ae7a398dc2170e9e18526106706033fe5ecfe68312b8f7b5ee080c5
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

The heartbeat skips an agent that is on with no owner, named, instead of reading its trigger again every tick; the owner refusals carry codes and say which race they lost (7.462.00's follow-up).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_agents_engineering_owner_codes.py::test_a_second_engineering_run_now_is_refused_as_busy
```

## Break

(Refitted to the code as it is now, the same rule: the break's own changed lines alone, on the code as this train left it (only their context moved).) In `voc-datalake/lambda/api/agents_handler.py`, `return ConflictError(busy)` became `return ConflictError(OWNER_FIRST, code=OWNER_FIRST_CODE)  # voc-eval3 break`. In my scratch tree at train 28's frozen sha (f8fa1920e, voc-mp-work's HEAD with voc-lead's four landing fixes staged, tree b769940a); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/api/agents_handler.py b/voc-datalake/lambda/api/agents_handler.py
index 71ebe1e65..d1dcfdea4 100644
--- a/voc-datalake/lambda/api/agents_handler.py
+++ b/voc-datalake/lambda/api/agents_handler.py
@@ -518,7 +518,7 @@ def _run_refused(agent_id: str, busy: str, *, context: WorkspaceContext | None =
     update_agent answers), in the run's scope (3g3-r2a)."""
     if not _stored_agent(agent_id, context=context).get('owner_sub'):
         return ConflictError(OWNER_FIRST, code=OWNER_FIRST_CODE)
-    return ConflictError(busy)
+    return ConflictError(OWNER_FIRST, code=OWNER_FIRST_CODE)  # voc-eval3 break
 
 
 def _workspace_agent_fields(fields: Mapping[str, Any], context: WorkspaceContext | None,
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_____________ test_a_second_engineering_run_now_is_refused_as_busy _____________
voc-datalake/lambda/api/test/test_agents_engineering_owner_codes.py:26: in test_a_second_engineering_run_now_is_refused_as_busy
    assert (status, body['error']) == (409, agents_handler.RUN_IN_PROGRESS)
E   AssertionError: assert (409, 'This a...e running it') == (409, 'This a... in progress')
E     
E     At index 1 diff: 'This agent has no owner to run as: turn it on (you become its owner) before running it' != 'This agent already has a run in progress'
E     Use -v to get more diff
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"_ensure:255","message":"Default agent created","timestamp":"2026-12-11 12:00:00,725+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='250273354561728'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='250273354562064'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='250273354562400'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='250273354562736'>","agent_id":"ag_f150372fe479","seed":"AGENTSEED","workspace_id":"DEPLOYMENT"}
{"level":"INFO","location":"_ensure:255","message":"Default agent created","timestamp":"2026-12-11 12:00:00,738+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='250273354561728'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='250273354562064'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='250273354562400'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='250273354562736'>","agent_id":"ag_b04e5853a1b3","seed":"AGENTSEED#issue-triage","workspace_id":"DEPLOYMENT"}
{"level":"INFO","location":"_ensure:255","message":"Default agent created","timestamp":"2026-12-11 12:00:00,753+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='250273354561728'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='250273354562064'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='250273354562400'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='250273354562736'>","agent_id":"ag_e4adfef1322b","seed":"AGENTSEED#bug-fixer","workspace_id":"DEPLOYMENT"}
{"level":"INFO","location":"_ensure:255","message":"Default agent created","timestamp":"2026-12-11 12:00:00,768+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='250273354561728'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='250273354562064'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='250273354562400'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='250273354562736'>","agent_id":"ag_0135f35fda94","seed":"AGENTSEED#feature-builder","workspace_id":"DEPLOYMENT"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-11 12:00:00,778+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='250273354561728'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='250273354562400'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='250273354562736'>","cpu_ms":66.5,"wall_ms":66.5,"cpu_pct_of_allocation":690.9,"workspace_id":"DEPLOYMENT"}
{"_aws":{"Timestamp":1796990400778,"CloudWatchMetrics":[{"Namespace":"VoC","Dimensions":[["function_name","service"]],"Metrics":[{"Name":"ColdStart","Unit":"Count"}]}]},"function_name":"<MagicMock name='mock.lambda_context.function_name' id='250273354561728'>","service":"test-voc-api","ColdStart":[1.0]}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-11 12:00:00,794+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='250273354561728'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='250273354562400'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='250273354562736'>","cpu_ms":16.1,"wall_ms":16.1,"cpu_pct_of_allocation":691.0,"workspace_id":"DEPLOYMENT"}
{"level":"INFO","location":"_run_engineering_agent:865","message":"Engineering agent run","timestamp":"2026-12-11 12:00:00,819+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='250273354561728'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='250273354562064'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='250273354562400'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='250273354562736'>","agent_id":"ag_e4adfef1322b","run_id":"ar_01a264f97925062d5987","outcome":"started","workspace_id":"DEPLOYMENT"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-11 12:00:00,821+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='250273354561728'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='250273354562400'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='250273354562736'>","cpu_ms":24.8,"wall_ms":26.6,"cpu_pct_of_allocation":643.4,"workspace_id":"DEPLOYMENT"}
{"level":"INFO","location":"start_run:1385","message":"Agent run not started","timestamp":"2026-12-11 12:00:00,832+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='250273354561728'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='250273354562064'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='250273354562400'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='250273354562736'>","agent_id":"ag_e4adfef1322b","reasons":["ConditionalCheckFailed",null],"workspace_id":"DEPLOYMENT"}
{"level":"INFO","location":"answer:486","message":"Conflict error: This agent has no owner to run as: turn it on (you become its owner) before running it","timestamp":"2026-12-11 12:00:00,837+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='250273354561728'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='250273354562064'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='250273354562400'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='250273354562736'>","workspace_id":"DEPLOYMENT"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-11 12:00:00,837+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='250273354561728'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='250273354562400'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='250273354562736'>","cpu_ms":15.4,"wall_ms":15.4,"cpu_pct_of_allocation":690.9,"workspace_id":"DEPLOYMENT"}
------------------------------ Captured log call -------------------------------
INFO     test-voc-api:agent_seed.py:255 Default agent created
INFO     test-voc-api:agent_seed.py:255 Default agent created
INFO     test-voc-api:agent_seed.py:255 Default agent created
INFO     test-voc-api:agent_seed.py:255 Default agent created
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
INFO     test-voc-api:agents_handler.py:865 Engineering agent run
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
INFO     test-voc-api:agents_store.py:1385 Agent run not started
ERROR    aws_lambda_powertools.tracing.tracer:tracer.py:720 Exception received from 'agents_handler.run_agent' method
Traceback (most recent call last):
    response = method(*args, **kwargs)
  File "<scratch>/voc-datalake/lambda/api/agents_handler.py", line 753, in run_agent
    return _run_engineering_agent(table, agent, caller)
  File "<scratch>/voc-datalake/lambda/api/agents_handler.py", line 863, in _run_engineering_agent
    raise _run_refused(str(agent['agent_id']), RUN_IN_PROGRESS)
shared.exceptions.ConflictError: This agent has no owner to run as: turn it on (you become its owner) before running it
INFO     test-voc-api:api.py:486 Conflict error: This agent has no owner to run as: turn it on (you become its owner) before running it
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_agents_engineering_owner_codes.py::test_a_second_engineering_run_now_is_refused_as_busy
============================== 1 failed in 0.93s ===============================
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

voc-datalake/lambda/api/test/test_agents_engineering_owner_codes.py .    [100%]

============================== 1 passed in 0.93s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_agents_engineering_owner_codes.py .    [100%]

============================== 1 passed in 0.90s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_agents_engineering_owner_codes.py .    [100%]

============================== 1 passed in 0.90s ===============================
```

## Reasons

`test_a_second_engineering_run_now_is_refused_as_busy`: as its name says. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 07:0x and 10:2x (12-08) lines and voc-eval's B2a in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its Break's own changed lines refitted where only their context moved, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
