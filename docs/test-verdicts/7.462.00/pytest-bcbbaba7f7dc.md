---
item: 7.462.00
test: voc-datalake/lambda/api/test/test_agents_owner_first.py::TestAStoredNullOwner::test_an_agent_whose_owner_is_null_is_edited_then_adopted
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_agents_owner_first.py::TestAStoredNullOwner::test_an_agent_whose_owner_is_null_is_edited_then_adopted
```

## Break

In `voc-datalake/lambda/api/agents_handler.py`, `return {'owner_sub': caller.subject}` became `return {}  # voc-eval3 break`. In my scratch tree at train 28's frozen sha (f8fa1920e, voc-mp-work's HEAD with voc-lead's four landing fixes staged, tree b769940a); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/api/agents_handler.py b/voc-datalake/lambda/api/agents_handler.py
index 5bde67894..86dc79c6a 100644
--- a/voc-datalake/lambda/api/agents_handler.py
+++ b/voc-datalake/lambda/api/agents_handler.py
@@ -471,7 +471,7 @@ def _owner_when_turned_on(fields: Mapping[str, Any], caller: Caller) -> dict[str
     own path); nothing for an agent that has an owner."""
     if fields.get('owner_sub') or store.is_engineering_agent(fields):
         return {}
-    return {'owner_sub': caller.subject}
+    return {}  # voc-eval3 break
 
 
 def _refuse_ownerless_run(agent: Mapping[str, Any]) -> None:
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_ TestAStoredNullOwner.test_an_agent_whose_owner_is_null_is_edited_then_adopted _
voc-datalake/lambda/api/test/test_agents_owner_first.py:95: in test_an_agent_whose_owner_is_null_is_edited_then_adopted
    assert (status, body['agent']['owner_sub']) == (200, ADMIN)
E   AssertionError: assert (200, None) == (200, 'admin-sub')
E     
E     At index 1 diff: None != 'admin-sub'
E     Use -v to get more diff
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"create_agent:603","message":"Agent created","timestamp":"2026-12-11 12:00:00,584+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='254129233520896'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='254129233521232'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='254129233521568'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='254129233521904'>","agent_id":"ag_346b931e04c0","workspace_id":"DEPLOYMENT"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-11 12:00:00,585+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='254129233520896'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='254129233521568'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='254129233521904'>","cpu_ms":10.9,"wall_ms":10.9,"cpu_pct_of_allocation":691.0,"workspace_id":"DEPLOYMENT"}
{"_aws":{"Timestamp":1796990400586,"CloudWatchMetrics":[{"Namespace":"VoC","Dimensions":[["function_name","service"]],"Metrics":[{"Name":"ColdStart","Unit":"Count"}]}]},"function_name":"<MagicMock name='mock.lambda_context.function_name' id='254129233520896'>","service":"test-voc-api","ColdStart":[1.0]}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-11 12:00:00,602+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='254129233520896'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='254129233521568'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='254129233521904'>","cpu_ms":13.4,"wall_ms":13.4,"cpu_pct_of_allocation":691.0,"workspace_id":"DEPLOYMENT"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-11 12:00:00,610+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='254129233520896'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='254129233521568'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='254129233521904'>","cpu_ms":7.6,"wall_ms":7.6,"cpu_pct_of_allocation":690.9,"workspace_id":"DEPLOYMENT"}
------------------------------ Captured log call -------------------------------
INFO     test-voc-api:agents_handler.py:603 Agent created
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_agents_owner_first.py::TestAStoredNullOwner::test_an_agent_whose_owner_is_null_is_edited_then_adopted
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

============================== 1 passed in 0.72s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_agents_owner_first.py .                [100%]

============================== 1 passed in 0.73s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_agents_owner_first.py .                [100%]

============================== 1 passed in 0.73s ===============================
```

## Reasons

An edit of an ownerless agent stores ``owner_sub`` as NULL (the store's set_clause): the next writes are held to "no owner", which NULL is, and turning it on adopts it. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (4 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 07:0x and 10:2x (12-08) lines and voc-eval's B2a in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: train 29's frozen sha (e1b8b3850): the entry moved with r2a and r2b's edits to the agents' files its test reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 29's frozen sha (e1b8b3850) with voc-lead's landing fix staged (tree 43c81783), taken for voc-eval (the Mac's 16:06 split, voc-eval's t29_part2.json): the entry moved with the train's edits to the files its test reads; the verdict's own Break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
