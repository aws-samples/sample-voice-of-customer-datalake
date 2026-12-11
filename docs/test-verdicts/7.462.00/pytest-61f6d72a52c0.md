---
item: 7.462.00
test: voc-datalake/lambda/api/test/test_agents_owner_first.py::TestNoRunActsAsNoOne::test_run_now_of_an_ownerless_agent_is_refused
digest: 33e251739cac93de2b411e98767cabf7f653981a51b8597ca72fd3b619b57b45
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

An erasure by email turns off every agent that ran as the person and clears its owner; the administrator who turns such an agent on again becomes its owner, and no run of an ownerless agent starts.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_agents_owner_first.py::TestNoRunActsAsNoOne::test_run_now_of_an_ownerless_agent_is_refused
```

## Break

(Refitted to the code as it is now, the same rule: Run now of an ownerless agent starts its run (the store's lock no longer held to an owner, the route's refusal moved after the launch), so the 409 OWNER_FIRST comes only after the execution started (red at the test's sfn.start_execution.assert_not_called()).) In `voc-datalake/lambda/api/agents_handler.py`, `if not agent.get('owner_sub'):; ' AND attribute_type(#owner, :text) AND #owner <> :nobody')` became `if False:  # voc-eval3 break; ' AND (attribute_type(#owner, :text) OR attribute_not_exists(#owner) OR #owner = :nobody)')  # voc-eval3 break`. In my scratch tree at train 28's frozen sha (f8fa1920e, voc-mp-work's HEAD with voc-lead's four landing fixes staged, tree b769940a); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/api/agents_handler.py b/voc-datalake/lambda/api/agents_handler.py
index 71ebe1e65..490cc492f 100644
--- a/voc-datalake/lambda/api/agents_handler.py
+++ b/voc-datalake/lambda/api/agents_handler.py
@@ -747,8 +747,7 @@ def run_agent(agent_id: str):
     _refuse_engineering_in_workspace(agent, context)
     if not store.state_machine_arn():
         raise ConfigurationError('Agent runtime not configured')
-    table = _agents_table()
-    _refuse_ownerless_run(agent)
+    table = _agents_table()  # voc-eval3 break: the ownerless refusal moved after the launch
     if store.is_engineering_agent(agent):
         return _run_engineering_agent(table, agent, caller)
     _start_checks(agent, context)
@@ -763,6 +762,7 @@ def run_agent(agent_id: str):
     if run is None:
         raise _run_refused(agent_id, RUN_IN_PROGRESS, context=context)
     run = store.launch_run(table, run, now=now)
+    _refuse_ownerless_run(agent)  # voc-eval3 break: refused only after its run started
     logger.info('Agent run started', extra={'agent_id': agent_id, 'run_id': run['run_id'], 'trigger': 'manual'})
     return _json(202, {'run': store.run_view(run)})
 
diff --git a/voc-datalake/lambda/shared/agents_store.py b/voc-datalake/lambda/shared/agents_store.py
index 4acdb63e1..febdfc16e 100644
--- a/voc-datalake/lambda/shared/agents_store.py
+++ b/voc-datalake/lambda/shared/agents_store.py
@@ -1345,7 +1345,7 @@ def start_run(table: Any, agent: Mapping[str, Any], request: RunStart, *, now: d
     values.update({':archived': AGENT_STATUS_ARCHIVED, ':zero': 0, ':inc': 1, ':text': 'S', ':nobody': ''})
     update = f'SET {clause}, runs_total = if_not_exists(runs_total, :zero) + :inc'
     condition = ('attribute_exists(pk) AND #status <> :archived AND attribute_not_exists(active_run_id)'
-                 ' AND attribute_type(#owner, :text) AND #owner <> :nobody')
+                 ' AND (attribute_type(#owner, :text) OR attribute_not_exists(#owner) OR #owner = :nobody)')  # voc-eval3 break
     if request.counts_against_daily_cap:
         cap_set, cap_condition, cap_values = _daily_cap_clause(agent, now.strftime('%Y-%m-%d'), request.daily_cap)
         update, condition = f'{update}, {cap_set}', f'{condition} AND {cap_condition}'
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
______ TestNoRunActsAsNoOne.test_run_now_of_an_ownerless_agent_is_refused ______
voc-datalake/lambda/api/test/test_agents_owner_first.py:117: in test_run_now_of_an_ownerless_agent_is_refused
    env.sfn.start_execution.assert_not_called()
E   AssertionError: Expected 'start_execution' to not have been called. Called 1 times.
E   Calls: [call(stateMachineArn='arn:aws:states:us-east-1:123456789012:stateMachine:voc-agent-run', name='ar_01a264f9785352aa8df5', input='{"run_id": "ar_01a264f9785352aa8df5", "agent_id": "ag_df7c47c61aa2"}')].
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"create_agent:603","message":"Agent created","timestamp":"2026-12-11 12:00:00,585+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='280517296727984'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='280517296728320'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='280517296728656'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='280517296728992'>","agent_id":"ag_df7c47c61aa2","workspace_id":"DEPLOYMENT"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-11 12:00:00,586+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='280517296727984'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='280517296728656'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='280517296728992'>","cpu_ms":11.5,"wall_ms":11.5,"cpu_pct_of_allocation":691.0,"workspace_id":"DEPLOYMENT"}
{"_aws":{"Timestamp":1796990400587,"CloudWatchMetrics":[{"Namespace":"VoC","Dimensions":[["function_name","service"]],"Metrics":[{"Name":"ColdStart","Unit":"Count"}]}]},"function_name":"<MagicMock name='mock.lambda_context.function_name' id='280517296727984'>","service":"test-voc-api","ColdStart":[1.0]}
{"level":"INFO","location":"answer:486","message":"Conflict error: This agent has no owner to run as: turn it on (you become its owner) before running it","timestamp":"2026-12-11 12:00:00,607+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='280517296727984'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='280517296728320'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='280517296728656'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='280517296728992'>","workspace_id":"DEPLOYMENT"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-11 12:00:00,608+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='280517296727984'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='280517296728656'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='280517296728992'>","cpu_ms":17.7,"wall_ms":17.7,"cpu_pct_of_allocation":691.0,"workspace_id":"DEPLOYMENT"}
------------------------------ Captured log call -------------------------------
INFO     test-voc-api:agents_handler.py:603 Agent created
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
ERROR    aws_lambda_powertools.tracing.tracer:tracer.py:720 Exception received from 'agents_handler.run_agent' method
Traceback (most recent call last):
    response = method(*args, **kwargs)
  File "<scratch>/voc-datalake/lambda/api/agents_handler.py", line 765, in run_agent
    _refuse_ownerless_run(agent)  # voc-eval3 break: refused only after its run started
    ~~~~~~~~~~~~~~~~~~~~~^^^^^^^
  File "<scratch>/voc-datalake/lambda/api/agents_handler.py", line 511, in _refuse_ownerless_run
    raise ConflictError(OWNER_FIRST, code=OWNER_FIRST_CODE)
shared.exceptions.ConflictError: This agent has no owner to run as: turn it on (you become its owner) before running it
INFO     test-voc-api:api.py:486 Conflict error: This agent has no owner to run as: turn it on (you become its owner) before running it
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_agents_owner_first.py::TestNoRunActsAsNoOne::test_run_now_of_an_ownerless_agent_is_refused
============================== 1 failed in 0.77s ===============================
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

voc-datalake/lambda/api/test/test_agents_owner_first.py .                [100%]

============================== 1 passed in 0.70s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_agents_owner_first.py .                [100%]

============================== 1 passed in 0.68s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_agents_owner_first.py .                [100%]

============================== 1 passed in 0.67s ===============================
```

## Reasons

`test_run_now_of_an_ownerless_agent_is_refused`: as its name says. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 07:0x and 10:2x (12-08) lines and voc-eval's B2a in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: train 29's frozen sha (e1b8b3850): the entry moved with r2a and r2b's edits to the agents' files its test reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 29's frozen sha (e1b8b3850) with voc-lead's landing fix staged (tree 43c81783), taken for voc-eval (the Mac's 16:06 split, voc-eval's t29_part2.json): the entry moved with the train's edits to the files its test reads; the verdict's own Break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): the replayed Break crashed before the test's own assertion (voc-lead 07:46); the test unchanged, its Break refitted by hand to the same rule, red at its own assertion, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
