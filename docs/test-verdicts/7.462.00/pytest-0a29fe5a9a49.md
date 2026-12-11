---
item: 7.462.00
test: voc-datalake/lambda/api/test/test_agents_owner_first.py::TestAnEditRacingTheErasure::test_a_write_keeping_the_owner_read_before_it_is_refused[a-null-owner-turning-it-on]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_agents_owner_first.py::TestAnEditRacingTheErasure::test_a_write_keeping_the_owner_read_before_it_is_refused[a-null-owner-turning-it-on]'
```

## Break

In `voc-datalake/lambda/api/agents_handler.py`, `return read.get('owner_sub') or None` became `return store.ANY_OWNER  # voc-eval3 break`. In my scratch tree at train 28's frozen sha (f8fa1920e, voc-mp-work's HEAD with voc-lead's four landing fixes staged, tree b769940a); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/api/agents_handler.py b/voc-datalake/lambda/api/agents_handler.py
index 5bde67894..554f8c713 100644
--- a/voc-datalake/lambda/api/agents_handler.py
+++ b/voc-datalake/lambda/api/agents_handler.py
@@ -462,7 +462,7 @@ def _owner_kept(fields: Mapping[str, Any], read: Mapping[str, Any]) -> object:
     owner = fields.get('owner_sub', read.get('owner_sub'))
     if owner and owner != read.get('owner_sub'):
         return store.ANY_OWNER
-    return read.get('owner_sub') or None
+    return store.ANY_OWNER  # voc-eval3 break
 
 
 def _owner_when_turned_on(fields: Mapping[str, Any], caller: Caller) -> dict[str, str]:
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_ TestAnEditRacingTheErasure.test_a_write_keeping_the_owner_read_before_it_is_refused[a-null-owner-turning-it-on] _
voc-datalake/lambda/api/test/test_agents_owner_first.py:193: in test_a_write_keeping_the_owner_read_before_it_is_refused
    assert (status, body.get('error'), stored['enabled'], 'owner_sub' in stored) == (
E   assert (200, None, True, True) == (409, "This a... False, False)
E     
E     At index 0 diff: 200 != 409
E     Use -v to get more diff
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"create_agent:603","message":"Agent created","timestamp":"2026-12-11 12:00:00,561+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='246544128960432'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='246544128960768'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='246544128961104'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='246544128961440'>","agent_id":"ag_dfae0d1257b5","workspace_id":"DEPLOYMENT"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-11 12:00:00,562+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='246544128960432'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='246544128961104'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='246544128961440'>","cpu_ms":11.0,"wall_ms":11.0,"cpu_pct_of_allocation":691.0,"workspace_id":"DEPLOYMENT"}
{"_aws":{"Timestamp":1796990400562,"CloudWatchMetrics":[{"Namespace":"VoC","Dimensions":[["function_name","service"]],"Metrics":[{"Name":"ColdStart","Unit":"Count"}]}]},"function_name":"<MagicMock name='mock.lambda_context.function_name' id='246544128960432'>","service":"test-voc-api","ColdStart":[1.0]}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-11 12:00:00,579+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='246544128960432'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='246544128961104'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='246544128961440'>","cpu_ms":16.3,"wall_ms":16.3,"cpu_pct_of_allocation":691.0,"workspace_id":"DEPLOYMENT"}
------------------------------ Captured log call -------------------------------
INFO     test-voc-api:agents_handler.py:603 Agent created
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_agents_owner_first.py::TestAnEditRacingTheErasure::test_a_write_keeping_the_owner_read_before_it_is_refused[a-null-owner-turning-it-on]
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

============================== 1 passed in 0.69s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_agents_owner_first.py .                [100%]

============================== 1 passed in 0.69s ===============================
```

## Reasons

`test_a_write_keeping_the_owner_read_before_it_is_refused`: as its name says. This case: `a-null-owner-turning-it-on`. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (5 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 07:0x and 10:2x (12-08) lines and voc-eval's B2a in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: train 29's frozen sha (e1b8b3850): the entry moved with r2a and r2b's edits to the agents' files its test reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 29's frozen sha (e1b8b3850) with voc-lead's landing fix staged (tree 43c81783), taken for voc-eval (the Mac's 16:06 split, voc-eval's t29_part2.json): the entry moved with the train's edits to the files its test reads; the verdict's own Break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
