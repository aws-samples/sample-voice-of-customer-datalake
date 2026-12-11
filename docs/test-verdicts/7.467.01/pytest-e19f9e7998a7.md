---
item: 7.467.01
test: voc-datalake/lambda/api/test/test_agents_owner_codes.py::TestOwnerFirst::test_a_run_now_an_erasure_beat_to_the_lock_says_no_owner_not_busy
digest: 15186e40d044e1b64b86737f72cde6179c8af52a7bdcf41e6a70da664277ec78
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_agents_owner_codes.py::TestOwnerFirst::test_a_run_now_an_erasure_beat_to_the_lock_says_no_owner_not_busy
```

## Break

(Refitted to the code as it is now, the same rule: a start whose lock refused it never reads the agent again for its owner, so a Run now an erasure beat to the lock is answered busy (RUN_IN_PROGRESS, its 409 carrying the busy code), never OWNER_FIRST.) In `voc-datalake/lambda/api/agents_handler.py`, `if not _stored_agent(agent_id).get('owner_sub'):` became `if False:  # voc-eval3 break`. In my scratch tree at train 28's frozen sha (f8fa1920e, voc-mp-work's HEAD with voc-lead's four landing fixes staged, tree b769940a); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/api/agents_handler.py b/voc-datalake/lambda/api/agents_handler.py
index 71ebe1e65..c9c2e7b9b 100644
--- a/voc-datalake/lambda/api/agents_handler.py
+++ b/voc-datalake/lambda/api/agents_handler.py
@@ -516,9 +516,9 @@ def _run_refused(agent_id: str, busy: str, *, context: WorkspaceContext | None =
     route read it (an erasure won the race: agents_store.start_run and agent_run_resume hold the lock to an owner),
     else ``busy``, read again strongly consistent (``_stored_agent``: 404 for one archived or gone meanwhile, as
     update_agent answers), in the run's scope (3g3-r2a)."""
-    if not _stored_agent(agent_id, context=context).get('owner_sub'):
+    if False:  # voc-eval3 break
         return ConflictError(OWNER_FIRST, code=OWNER_FIRST_CODE)
-    return ConflictError(busy)
+    return ConflictError(busy, code='agent_busy')  # voc-eval3 break
 
 
 def _workspace_agent_fields(fields: Mapping[str, Any], context: WorkspaceContext | None,
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_ TestOwnerFirst.test_a_run_now_an_erasure_beat_to_the_lock_says_no_owner_not_busy _
voc-datalake/lambda/api/test/test_agents_owner_codes.py:54: in test_a_run_now_an_erasure_beat_to_the_lock_says_no_owner_not_busy
    assert (status, body['error'], body['code']) == (
E   AssertionError: assert (409, 'This a... 'agent_busy') == (409, 'This a...wner_missing')
E     
E     At index 1 diff: 'This agent already has a run in progress' != 'This agent has no owner to run as: turn it on (you become its owner) before running it'
E     Use -v to get more diff
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"create_agent:603","message":"Agent created","timestamp":"2026-12-11 12:00:00,527+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='271648662348736'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='271648662349072'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='271648662349408'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='271648662349744'>","agent_id":"ag_2a8cab4f11ed","workspace_id":"DEPLOYMENT"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-11 12:00:00,527+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='271648662348736'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='271648662349408'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='271648662349744'>","cpu_ms":9.8,"wall_ms":9.8,"cpu_pct_of_allocation":691.0,"workspace_id":"DEPLOYMENT"}
{"_aws":{"Timestamp":1796990400528,"CloudWatchMetrics":[{"Namespace":"VoC","Dimensions":[["function_name","service"]],"Metrics":[{"Name":"ColdStart","Unit":"Count"}]}]},"function_name":"<MagicMock name='mock.lambda_context.function_name' id='271648662348736'>","service":"test-voc-api","ColdStart":[1.0]}
{"level":"INFO","location":"start_run:1385","message":"Agent run not started","timestamp":"2026-12-11 12:00:00,539+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='271648662348736'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='271648662349072'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='271648662349408'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='271648662349744'>","agent_id":"ag_2a8cab4f11ed","reasons":["ConditionalCheckFailed",null],"workspace_id":"DEPLOYMENT"}
{"level":"INFO","location":"answer:486","message":"Conflict error: This agent already has a run in progress","timestamp":"2026-12-11 12:00:00,540+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='271648662348736'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='271648662349072'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='271648662349408'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='271648662349744'>","workspace_id":"DEPLOYMENT"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-11 12:00:00,540+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='271648662348736'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='271648662349408'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='271648662349744'>","cpu_ms":12.1,"wall_ms":12.1,"cpu_pct_of_allocation":690.9,"workspace_id":"DEPLOYMENT"}
------------------------------ Captured log call -------------------------------
INFO     test-voc-api:agents_handler.py:603 Agent created
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
INFO     test-voc-api:agents_store.py:1385 Agent run not started
ERROR    aws_lambda_powertools.tracing.tracer:tracer.py:720 Exception received from 'agents_handler.run_agent' method
Traceback (most recent call last):
    response = method(*args, **kwargs)
  File "<scratch>/voc-datalake/lambda/api/agents_handler.py", line 764, in run_agent
    raise _run_refused(agent_id, RUN_IN_PROGRESS, context=context)
shared.exceptions.ConflictError: This agent already has a run in progress
INFO     test-voc-api:api.py:486 Conflict error: This agent already has a run in progress
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_agents_owner_codes.py::TestOwnerFirst::test_a_run_now_an_erasure_beat_to_the_lock_says_no_owner_not_busy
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

voc-datalake/lambda/api/test/test_agents_owner_codes.py .                [100%]

============================== 1 passed in 0.65s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_agents_owner_codes.py .                [100%]

============================== 1 passed in 0.65s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_agents_owner_codes.py .                [100%]

============================== 1 passed in 0.64s ===============================
```

## Reasons

`test_a_run_now_an_erasure_beat_to_the_lock_says_no_owner_not_busy`: as its name says. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (3 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 07:0x and 10:2x (12-08) lines and voc-eval's B2a in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: train 29's frozen sha (e1b8b3850): the entry moved with r2a and r2b's edits to the agents' files, which also moved the code its Break edits, so the Break is the same rule refitted to today's lines; replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): the replayed Break crashed before the test's own assertion (voc-lead 07:46); the test unchanged, its Break refitted by hand to the same rule, red at its own assertion, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
