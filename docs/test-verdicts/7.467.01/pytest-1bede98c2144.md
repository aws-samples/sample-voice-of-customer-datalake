---
item: 7.467.01
test: voc-datalake/lambda/api/test/test_agents_owner_codes.py::TestOwnerMoved::test_an_agent_archived_meanwhile_is_404_not_owner_moved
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_agents_owner_codes.py::TestOwnerMoved::test_an_agent_archived_meanwhile_is_404_not_owner_moved
```

## Break

In `voc-datalake/lambda/shared/agents_store.py`, `return found is not None and (allow_archived or found.get('status') != AGENT_STATUS_ARCHIVED)` became `return True  # voc-eval3 break`. In my scratch tree at train 28's frozen sha (f8fa1920e, voc-mp-work's HEAD with voc-lead's four landing fixes staged, tree b769940a); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/agents_store.py b/voc-datalake/lambda/shared/agents_store.py
index 4acdb63e1..4231f3e5f 100644
--- a/voc-datalake/lambda/shared/agents_store.py
+++ b/voc-datalake/lambda/shared/agents_store.py
@@ -864,7 +864,7 @@ def _still_there(table: Any, agent_id: str, workspace: WorkspaceScope | None, al
     """Whether an agent whose conditioned update failed still exists (and, unless ``allow_archived``, is not archived),
     read strongly consistent (``get_agent``): then its owner moved (409), else it is gone (404, as before 7.462.00)."""
     found = get_agent(table, agent_id, workspace=workspace)
-    return found is not None and (allow_archived or found.get('status') != AGENT_STATUS_ARCHIVED)
+    return True  # voc-eval3 break
 
 
 def set_agent_attributes(table: Any, agent_id: str, fields: Mapping[str, Any], *,
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
____ TestOwnerMoved.test_an_agent_archived_meanwhile_is_404_not_owner_moved ____
voc-datalake/lambda/api/test/test_agents_owner_codes.py:99: in test_an_agent_archived_meanwhile_is_404_not_owner_moved
    assert status == 404
E   assert 409 == 404
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"create_agent:603","message":"Agent created","timestamp":"2026-12-11 12:00:00,546+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='278962304737904'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='278962304738240'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='278962304738576'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='278962304738912'>","agent_id":"ag_0238ec129066","workspace_id":"DEPLOYMENT"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-11 12:00:00,546+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='278962304737904'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='278962304738576'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='278962304738912'>","cpu_ms":10.4,"wall_ms":10.4,"cpu_pct_of_allocation":691.0,"workspace_id":"DEPLOYMENT"}
{"_aws":{"Timestamp":1796990400547,"CloudWatchMetrics":[{"Namespace":"VoC","Dimensions":[["function_name","service"]],"Metrics":[{"Name":"ColdStart","Unit":"Count"}]}]},"function_name":"<MagicMock name='mock.lambda_context.function_name' id='278962304737904'>","service":"test-voc-api","ColdStart":[1.0]}
{"level":"INFO","location":"answer:486","message":"Conflict error: This agent's owner changed meanwhile (an erasure may have cleared it): reload it and try again","timestamp":"2026-12-11 12:00:00,564+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='278962304737904'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='278962304738240'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='278962304738576'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='278962304738912'>","workspace_id":"DEPLOYMENT"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-11 12:00:00,564+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='278962304737904'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='278962304738576'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='278962304738912'>","cpu_ms":17.1,"wall_ms":17.1,"cpu_pct_of_allocation":691.0,"workspace_id":"DEPLOYMENT"}
------------------------------ Captured log call -------------------------------
INFO     test-voc-api:agents_handler.py:603 Agent created
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
ERROR    aws_lambda_powertools.tracing.tracer:tracer.py:720 Exception received from 'agents_handler.update_agent' method
Traceback (most recent call last):
  File "<scratch>/voc-datalake/lambda/shared/agents_store.py", line 848, in update_agent
    return _calls(table, workspace).update_item(
           ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~^
        Key=agent_key(agent_id, workspace=workspace), UpdateExpression=f'SET {clause}',
        ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
        ConditionExpression=condition, ExpressionAttributeNames=names, ExpressionAttributeValues=values,
        ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
        ReturnValues='ALL_NEW',
        ^^^^^^^^^^^^^^^^^^^^^^^
    )['Attributes']
    ^
    response = action(self, *args, **kwargs)
    response = getattr(parent.meta.client, operation_name)(*args, **params)
    return self._make_api_call(operation_name, kwargs)
           ~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^
  File "<scratch>/voc-datalake/lambda/shared/test/strict_iam.py", line 128, in judged_call
    return original(self, operation_name, api_params)
    return func(*args, **kwargs)
    raise error_class(parsed_response, operation_name)
botocore.errorfactory.ConditionalCheckFailedException: An error occurred (ConditionalCheckFailedException) when calling the UpdateItem operation: The conditional request failed

The above exception was the direct cause of the following exception:

Traceback (most recent call last):
    response = method(*args, **kwargs)
  File "<scratch>/voc-datalake/lambda/api/agents_handler.py", line 644, in update_agent
    updated = store.update_agent(_agents_table(), agent_id, fields, updated_by=caller.subject, now=store.utc_now(),
                                 workspace=_scope(context), owner_read=_owner_kept(fields, existing))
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
  File "<scratch>/voc-datalake/lambda/shared/agents_store.py", line 856, in update_agent
    raise ConflictError(OWNER_MOVED, code=OWNER_MOVED_CODE) from exc
shared.exceptions.ConflictError: This agent's owner changed meanwhile (an erasure may have cleared it): reload it and try again
INFO     test-voc-api:api.py:486 Conflict error: This agent's owner changed meanwhile (an erasure may have cleared it): reload it and try again
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_agents_owner_codes.py::TestOwnerMoved::test_an_agent_archived_meanwhile_is_404_not_owner_moved
============================== 1 failed in 0.71s ===============================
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

============================== 1 passed in 0.70s ===============================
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

## Reasons

`test_an_agent_archived_meanwhile_is_404_not_owner_moved`: as its name says. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 07:0x and 10:2x (12-08) lines and voc-eval's B2a in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: train 29's frozen sha (e1b8b3850): the entry moved with r2a and r2b's edits to the agents' files, which also moved the code its Break edits, so the Break is the same rule refitted to today's lines; replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 29's frozen sha (e1b8b3850) with voc-lead's landing fix staged (tree 43c81783), taken for voc-eval (the Mac's 16:06 split, voc-eval's t29_part2.json): the entry moved with the train's edits to the files its test reads; the verdict's own Break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
