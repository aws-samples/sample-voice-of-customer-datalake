---
item: 7.467.01
test: voc-datalake/lambda/api/test/test_agents_owner_codes.py::TestOwnerFirst::test_a_resume_an_erasure_beat_to_the_lock_says_no_owner_not_busy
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_agents_owner_codes.py::TestOwnerFirst::test_a_resume_an_erasure_beat_to_the_lock_says_no_owner_not_busy
```

## Break

(Refitted to the code as it is now, the same rule: a resume whose lock refused it never reads the agent again for its owner, so a resume an erasure beat to the lock is answered busy (its 409 carrying the busy code), never OWNER_FIRST.) In `voc-datalake/lambda/api/agents_handler.py`, `if not _stored_agent(agent_id).get('owner_sub'):` became `if False:  # voc-eval3 break`. In my scratch tree at train 28's frozen sha (f8fa1920e, voc-mp-work's HEAD with voc-lead's four landing fixes staged, tree b769940a); restored and checked byte for byte.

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
_ TestOwnerFirst.test_a_resume_an_erasure_beat_to_the_lock_says_no_owner_not_busy _
voc-datalake/lambda/api/test/test_agents_owner_codes.py:65: in test_a_resume_an_erasure_beat_to_the_lock_says_no_owner_not_busy
    assert (status, body['code']) == (409, agents_handler.OWNER_FIRST_CODE)
E   AssertionError: assert (409, 'agent_busy') == (409, 'agent_owner_missing')
E     
E     At index 1 diff: 'agent_busy' != 'agent_owner_missing'
E     Use -v to get more diff
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"create_agent:603","message":"Agent created","timestamp":"2026-12-11 12:00:00,550+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='264748782330816'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='264748782331152'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='264748782331488'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='264748782331824'>","agent_id":"ag_1eafa318355c","workspace_id":"DEPLOYMENT"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-11 12:00:00,551+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='264748782330816'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='264748782331488'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='264748782331824'>","cpu_ms":10.5,"wall_ms":10.5,"cpu_pct_of_allocation":690.9,"workspace_id":"DEPLOYMENT"}
{"_aws":{"Timestamp":1796990400551,"CloudWatchMetrics":[{"Namespace":"VoC","Dimensions":[["function_name","service"]],"Metrics":[{"Name":"ColdStart","Unit":"Count"}]}]},"function_name":"<MagicMock name='mock.lambda_context.function_name' id='264748782330816'>","service":"test-voc-api","ColdStart":[1.0]}
{"level":"INFO","location":"run_agent:766","message":"Agent run started","timestamp":"2026-12-11 12:00:00,567+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='264748782330816'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='264748782331152'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='264748782331488'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='264748782331824'>","agent_id":"ag_1eafa318355c","run_id":"ar_01a264f9782c43f54075","trigger":"manual","workspace_id":"DEPLOYMENT"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-11 12:00:00,567+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='264748782330816'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='264748782331488'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='264748782331824'>","cpu_ms":16.1,"wall_ms":16.1,"cpu_pct_of_allocation":690.9,"workspace_id":"DEPLOYMENT"}
{"level":"INFO","location":"answer:486","message":"Conflict error: This agent already has a run in progress","timestamp":"2026-12-11 12:00:00,593+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='264748782330816'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='264748782331152'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='264748782331488'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='264748782331824'>","workspace_id":"DEPLOYMENT"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-11 12:00:00,593+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='264748782330816'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='264748782331488'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='264748782331824'>","cpu_ms":20.7,"wall_ms":20.7,"cpu_pct_of_allocation":691.0,"workspace_id":"DEPLOYMENT"}
------------------------------ Captured log call -------------------------------
INFO     test-voc-api:agents_handler.py:603 Agent created
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
INFO     test-voc-api:agents_handler.py:766 Agent run started
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
ERROR    aws_lambda_powertools.tracing.tracer:tracer.py:720 Exception received from 'agents_handler.decide_run' method
Traceback (most recent call last):
  File "<scratch>/voc-datalake/lambda/shared/agent_run_resume.py", line 177, in resume_run
    store.transact(table, _resume_items(agent, run, record, count, now, workspace), workspace=workspace)
    ~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<scratch>/voc-datalake/lambda/shared/agents_store.py", line 297, in transact
    _transact(table, entries, workspace)
    ~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<scratch>/voc-datalake/lambda/shared/agents_store.py", line 307, in _transact
    table.meta.client.transact_write_items(TransactItems=[
    ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^
        {action: {'TableName': table.name, **body} for action, body in entry.items()} for entry in entries])
        ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
    return self._make_api_call(operation_name, kwargs)
           ~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^
  File "<scratch>/voc-datalake/lambda/shared/test/strict_iam.py", line 128, in judged_call
    return original(self, operation_name, api_params)
    return func(*args, **kwargs)
    raise error_class(parsed_response, operation_name)
botocore.errorfactory.TransactionCanceledException: An error occurred (TransactionCanceledException) when calling the TransactWriteItems operation: Transaction cancelled, please refer cancellation reasons for specific reasons [ConditionalCheckFailed, None]

The above exception was the direct cause of the following exception:

Traceback (most recent call last):
  File "<scratch>/voc-datalake/lambda/api/agents_handler.py", line 957, in _resume
    return agent_run_resume.resume_run(table, agent, run, record, now=store.utc_now(),
           ~~~~~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
                                       workspace=_scope(context))
                                       ^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<home>/.local/share/uv/python/cpython-3.15.2-linux-aarch64-gnu/lib/python3.15/unittest/mock.py", line 1176, in __call__
    return self._mock_call(*args, **kwargs)
           ~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^
  File "<home>/.local/share/uv/python/cpython-3.15.2-linux-aarch64-gnu/lib/python3.15/unittest/mock.py", line 1180, in _mock_call
    return self._execute_mock_call(*args, **kwargs)
           ~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^
  File "<home>/.local/share/uv/python/cpython-3.15.2-linux-aarch64-gnu/lib/python3.15/unittest/mock.py", line 1247, in _execute_mock_call
    result = effect(*args, **kwargs)
  File "<scratch>/voc-datalake/lambda/api/test/test_agents_owner_codes.py", line 31, in wrapped
    return real(*args, **kwargs)
  File "<scratch>/voc-datalake/lambda/shared/agent_run_resume.py", line 180, in resume_run
    raise ResumeRefused(_refusal(exc)) from exc
shared.agent_run_resume.ResumeRefused: agent_busy

The above exception was the direct cause of the following exception:

Traceback (most recent call last):
    response = method(*args, **kwargs)
  File "<scratch>/voc-datalake/lambda/api/agents_handler.py", line 992, in decide_run
    updated = _resume(table, agent, run, record, context)
  File "<scratch>/voc-datalake/lambda/api/agents_handler.py", line 961, in _resume
    raise _run_refused(str(agent['agent_id']), RUN_IN_PROGRESS, context=context) from refused
shared.exceptions.ConflictError: This agent already has a run in progress
INFO     test-voc-api:api.py:486 Conflict error: This agent already has a run in progress
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_agents_owner_codes.py::TestOwnerFirst::test_a_resume_an_erasure_beat_to_the_lock_says_no_owner_not_busy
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

============================== 1 passed in 0.69s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_agents_owner_codes.py .                [100%]

============================== 1 passed in 0.68s ===============================
```

## Reasons

`test_a_resume_an_erasure_beat_to_the_lock_says_no_owner_not_busy`: as its name says. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (3 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 07:0x and 10:2x (12-08) lines and voc-eval's B2a in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: train 29's frozen sha (e1b8b3850): the entry moved with r2a and r2b's edits to the agents' files, which also moved the code its Break edits, so the Break is the same rule refitted to today's lines; replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): the replayed Break crashed before the test's own assertion (voc-lead 07:46); the test unchanged, its Break refitted by hand to the same rule, red at its own assertion, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
