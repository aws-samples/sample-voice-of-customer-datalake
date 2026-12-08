---
item: 7.467.01
test: voc-datalake/lambda/api/test/test_agents_owner_codes.py::TestOwnerFirst::test_a_run_now_an_erasure_beat_to_the_lock_says_no_owner_not_busy
digest: 7ecc767b032539d5282ed26216bc3e655692757b976f4552fe5145cdd003bbbf
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-j/author
sha: e1b8b385074cb7dcba9d781425eedd348c981d4d
tree: 1ea02c5eaddf8745e4307efd1daf02a7ab97a2d1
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

(Refitted to the code as it is now, the same rule: a lock refusal never reads the agent again for its owner, so it always answers busy (r2a gave that read the run's context)) In `voc-datalake/lambda/api/agents_handler.py`, `if not _stored_agent(agent_id).get('owner_sub'):` became `if False:  # voc-eval3 break`. In my scratch tree at train 28's frozen sha (f8fa1920e, voc-mp-work's HEAD with voc-lead's four landing fixes staged, tree b769940a); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/api/agents_handler.py b/voc-datalake/lambda/api/agents_handler.py
index a0c77caec..51e400d03 100644
--- a/voc-datalake/lambda/api/agents_handler.py
+++ b/voc-datalake/lambda/api/agents_handler.py
@@ -511,7 +511,7 @@ def _run_refused(agent_id: str, busy: str, *, context: WorkspaceContext | None =
     route read it (an erasure won the race: agents_store.start_run and agent_run_resume hold the lock to an owner),
     else ``busy``, read again strongly consistent (``_stored_agent``: 404 for one archived or gone meanwhile, as
     update_agent answers), in the run's scope (3g3-r2a)."""
-    if not _stored_agent(agent_id, context=context).get('owner_sub'):
+    if False:  # voc-eval3 break
         return ConflictError(OWNER_FIRST, code=OWNER_FIRST_CODE)
     return ConflictError(busy)
 
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_ TestOwnerFirst.test_a_run_now_an_erasure_beat_to_the_lock_says_no_owner_not_busy _
voc-datalake/lambda/api/test/test_agents_owner_codes.py:54: in test_a_run_now_an_erasure_beat_to_the_lock_says_no_owner_not_busy
    assert (status, body['error'], body['code']) == (
                                   ^^^^^^^^^^^^
E   KeyError: 'code'
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"create_agent:598","message":"Agent created","timestamp":"2026-12-08 12:00:00,507+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='278002053600592'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='278002053600928'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='278002053601264'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='278002053601600'>","agent_id":"ag_009179cd2159","workspace_id":"DEPLOYMENT"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-08 12:00:00,508+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='278002053600592'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='278002053601264'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='278002053601600'>","cpu_ms":9.4,"wall_ms":9.4,"cpu_pct_of_allocation":690.9,"workspace_id":"DEPLOYMENT"}
{"_aws":{"Timestamp":1796731200508,"CloudWatchMetrics":[{"Namespace":"VoC","Dimensions":[["function_name","service"]],"Metrics":[{"Name":"ColdStart","Unit":"Count"}]}]},"function_name":"<MagicMock name='mock.lambda_context.function_name' id='278002053600592'>","service":"test-voc-api","ColdStart":[1.0]}
{"level":"INFO","location":"start_run:1385","message":"Agent run not started","timestamp":"2026-12-08 12:00:00,518+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='278002053600592'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='278002053600928'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='278002053601264'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='278002053601600'>","agent_id":"ag_009179cd2159","reasons":["ConditionalCheckFailed",null],"workspace_id":"DEPLOYMENT"}
{"level":"INFO","location":"answer:442","message":"Conflict error: This agent already has a run in progress","timestamp":"2026-12-08 12:00:00,520+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='278002053600592'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='278002053600928'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='278002053601264'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='278002053601600'>","workspace_id":"DEPLOYMENT"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-08 12:00:00,520+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='278002053600592'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='278002053601264'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='278002053601600'>","cpu_ms":11.7,"wall_ms":11.7,"cpu_pct_of_allocation":691.0,"workspace_id":"DEPLOYMENT"}
------------------------------ Captured log call -------------------------------
INFO     test-voc-api:agents_handler.py:598 Agent created
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
INFO     test-voc-api:agents_store.py:1385 Agent run not started
ERROR    aws_lambda_powertools.tracing.tracer:tracer.py:720 Exception received from 'agents_handler.run_agent' method
Traceback (most recent call last):
    response = method(*args, **kwargs)
  File "<scratch>/voc-datalake/lambda/api/agents_handler.py", line 750, in run_agent
    raise _run_refused(agent_id, RUN_IN_PROGRESS, context=context)
shared.exceptions.ConflictError: This agent already has a run in progress
INFO     test-voc-api:api.py:442 Conflict error: This agent already has a run in progress
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_agents_owner_codes.py::TestOwnerFirst::test_a_run_now_an_erasure_beat_to_the_lock_says_no_owner_not_busy
============================== 1 failed in 0.64s ===============================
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

============================== 1 passed in 0.61s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_agents_owner_codes.py .                [100%]

============================== 1 passed in 0.59s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_agents_owner_codes.py .                [100%]

============================== 1 passed in 0.59s ===============================
```

## Reasons

`test_a_run_now_an_erasure_beat_to_the_lock_says_no_owner_not_busy`: as its name says. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (3 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 07:0x and 10:2x (12-08) lines and voc-eval's B2a in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: train 29's frozen sha (e1b8b3850): the entry moved with r2a and r2b's edits to the agents' files, which also moved the code its Break edits, so the Break is the same rule refitted to today's lines; replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
