---
item: 7.467.01
test: voc-datalake/lambda/api/test/test_agents_owner_codes.py::TestOwnerFirst::test_a_run_now_refused_by_another_run_still_says_busy
digest: 7ecc767b032539d5282ed26216bc3e655692757b976f4552fe5145cdd003bbbf
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-j/author
sha: e1b8b385074cb7dcba9d781425eedd348c981d4d
tree: 43c817834b63e3e23f62b0427c0bca5eabbff28a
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_agents_owner_codes.py::TestOwnerFirst::test_a_run_now_refused_by_another_run_still_says_busy
```

## Break

In `voc-datalake/lambda/api/agents_handler.py`, `return ConflictError(busy)` became `return ConflictError(OWNER_FIRST, code=OWNER_FIRST_CODE)  # voc-eval3 break`. In my scratch tree at train 28's frozen sha (f8fa1920e, voc-mp-work's HEAD with voc-lead's four landing fixes staged, tree b769940a); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/api/agents_handler.py b/voc-datalake/lambda/api/agents_handler.py
index a0c77caec..d081020ac 100644
--- a/voc-datalake/lambda/api/agents_handler.py
+++ b/voc-datalake/lambda/api/agents_handler.py
@@ -513,7 +513,7 @@ def _run_refused(agent_id: str, busy: str, *, context: WorkspaceContext | None =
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
_____ TestOwnerFirst.test_a_run_now_refused_by_another_run_still_says_busy _____
voc-datalake/lambda/api/test/test_agents_owner_codes.py:74: in test_a_run_now_refused_by_another_run_still_says_busy
    assert (status, body['error']) == (409, agents_handler.RUN_IN_PROGRESS)
E   AssertionError: assert (409, 'This a...e running it') == (409, 'This a... in progress')
E     
E     At index 1 diff: 'This agent has no owner to run as: turn it on (you become its owner) before running it' != 'This agent already has a run in progress'
E     Use -v to get more diff
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"create_agent:598","message":"Agent created","timestamp":"2026-12-08 12:00:00,565+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='259223111701840'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='259223111702176'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='259223111702512'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='259223111702848'>","agent_id":"ag_7f75dbd51722","workspace_id":"DEPLOYMENT"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-08 12:00:00,566+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='259223111701840'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='259223111702512'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='259223111702848'>","cpu_ms":11.2,"wall_ms":11.2,"cpu_pct_of_allocation":690.9,"workspace_id":"DEPLOYMENT"}
{"_aws":{"Timestamp":1796731200567,"CloudWatchMetrics":[{"Namespace":"VoC","Dimensions":[["function_name","service"]],"Metrics":[{"Name":"ColdStart","Unit":"Count"}]}]},"function_name":"<MagicMock name='mock.lambda_context.function_name' id='259223111701840'>","service":"test-voc-api","ColdStart":[1.0]}
{"level":"INFO","location":"run_agent:752","message":"Agent run started","timestamp":"2026-12-08 12:00:00,584+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='259223111701840'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='259223111702176'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='259223111702512'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='259223111702848'>","agent_id":"ag_7f75dbd51722","run_id":"ar_01a25586643c205c57bc","trigger":"manual","workspace_id":"DEPLOYMENT"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-08 12:00:00,584+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='259223111701840'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='259223111702512'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='259223111702848'>","cpu_ms":17.3,"wall_ms":17.3,"cpu_pct_of_allocation":690.9,"workspace_id":"DEPLOYMENT"}
{"level":"INFO","location":"start_run:1385","message":"Agent run not started","timestamp":"2026-12-08 12:00:00,593+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='259223111701840'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='259223111702176'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='259223111702512'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='259223111702848'>","agent_id":"ag_7f75dbd51722","reasons":["ConditionalCheckFailed",null],"workspace_id":"DEPLOYMENT"}
{"level":"INFO","location":"answer:442","message":"Conflict error: This agent has no owner to run as: turn it on (you become its owner) before running it","timestamp":"2026-12-08 12:00:00,597+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='259223111701840'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='259223111702176'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='259223111702512'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='259223111702848'>","workspace_id":"DEPLOYMENT"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-08 12:00:00,597+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='259223111701840'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='259223111702512'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='259223111702848'>","cpu_ms":13.0,"wall_ms":13.0,"cpu_pct_of_allocation":691.0,"workspace_id":"DEPLOYMENT"}
------------------------------ Captured log call -------------------------------
INFO     test-voc-api:agents_handler.py:598 Agent created
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
INFO     test-voc-api:agents_handler.py:752 Agent run started
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
INFO     test-voc-api:agents_store.py:1385 Agent run not started
ERROR    aws_lambda_powertools.tracing.tracer:tracer.py:720 Exception received from 'agents_handler.run_agent' method
Traceback (most recent call last):
    response = method(*args, **kwargs)
  File "<scratch>/voc-datalake/lambda/api/agents_handler.py", line 750, in run_agent
    raise _run_refused(agent_id, RUN_IN_PROGRESS, context=context)
shared.exceptions.ConflictError: This agent has no owner to run as: turn it on (you become its owner) before running it
INFO     test-voc-api:api.py:442 Conflict error: This agent has no owner to run as: turn it on (you become its owner) before running it
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_agents_owner_codes.py::TestOwnerFirst::test_a_run_now_refused_by_another_run_still_says_busy
============================== 1 failed in 0.75s ===============================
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

voc-datalake/lambda/api/test/test_agents_owner_codes.py .                [100%]

============================== 1 passed in 0.71s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_agents_owner_codes.py .                [100%]

============================== 1 passed in 0.67s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_agents_owner_codes.py .                [100%]

============================== 1 passed in 0.69s ===============================
```

## Reasons

`test_a_run_now_refused_by_another_run_still_says_busy`: as its name says. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 07:0x and 10:2x (12-08) lines and voc-eval's B2a in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: train 29's frozen sha (e1b8b3850): the entry moved with r2a and r2b's edits to the agents' files, which also moved the code its Break edits, so the Break is the same rule refitted to today's lines; replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 29's frozen sha (e1b8b3850) with voc-lead's landing fix staged (tree 43c81783), taken for voc-eval (the Mac's 16:06 split, voc-eval's t29_part2.json): the entry moved with the train's edits to the files its test reads; the verdict's own Break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
