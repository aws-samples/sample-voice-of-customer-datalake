---
item: 7.462.00
test: voc-datalake/lambda/api/test/test_agents_owner_first.py::TestNoRunActsAsNoOne::test_run_now_of_an_ownerless_agent_is_refused
digest: 97c7805726031615f86547eb7df819f3fa71a0d24c75e7e2734abd1799029492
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

An erasure by email turns off every agent that ran as the person and clears its owner; the administrator who turns such an agent on again becomes its owner, and no run of an ownerless agent starts.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_agents_owner_first.py::TestNoRunActsAsNoOne::test_run_now_of_an_ownerless_agent_is_refused
```

## Break

In `voc-datalake/lambda/api/agents_handler.py`, `if not agent.get('owner_sub'):; ' AND attribute_type(#owner, :text) AND #owner <> :nobody')` became `if False:  # voc-eval3 break; ' AND (attribute_type(#owner, :text) OR attribute_not_exists(#owner) OR #owner = :nobody)')  # voc-eval3 break`. In my scratch tree at train 28's frozen sha (f8fa1920e, voc-mp-work's HEAD with voc-lead's four landing fixes staged, tree b769940a); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/api/agents_handler.py b/voc-datalake/lambda/api/agents_handler.py
index 5bde67894..6d3158a86 100644
--- a/voc-datalake/lambda/api/agents_handler.py
+++ b/voc-datalake/lambda/api/agents_handler.py
@@ -476,7 +476,7 @@ def _owner_when_turned_on(fields: Mapping[str, Any], caller: Caller) -> dict[str
 
 def _refuse_ownerless_run(agent: Mapping[str, Any]) -> None:
     """409 for a run of an agent with no ``owner_sub`` (Run now, a decided run's resume): it would act as no one."""
-    if not agent.get('owner_sub'):
+    if False:  # voc-eval3 break
         raise ConflictError(OWNER_FIRST, code=OWNER_FIRST_CODE)
 
 
diff --git a/voc-datalake/lambda/shared/agents_store.py b/voc-datalake/lambda/shared/agents_store.py
index ead471826..a2ccd28ed 100644
--- a/voc-datalake/lambda/shared/agents_store.py
+++ b/voc-datalake/lambda/shared/agents_store.py
@@ -1323,7 +1323,7 @@ def start_run(table: Any, agent: Mapping[str, Any], request: RunStart, *, now: d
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
voc-datalake/lambda/api/test/test_agents_owner_first.py:116: in test_run_now_of_an_ownerless_agent_is_refused
    assert (status, body['error']) == (409, agents_handler.OWNER_FIRST)
                    ^^^^^^^^^^^^^
E   KeyError: 'error'
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"create_agent:598","message":"Agent created","timestamp":"2026-12-08 12:00:00,586+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='268479004547392'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='268479004547728'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='268479004548064'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='268479004548400'>","agent_id":"ag_bbc4e3114d14","workspace_id":"DEPLOYMENT"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-08 12:00:00,587+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='268479004547392'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='268479004548064'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='268479004548400'>","cpu_ms":11.1,"wall_ms":11.1,"cpu_pct_of_allocation":690.8,"workspace_id":"DEPLOYMENT"}
{"_aws":{"Timestamp":1796731200587,"CloudWatchMetrics":[{"Namespace":"VoC","Dimensions":[["function_name","service"]],"Metrics":[{"Name":"ColdStart","Unit":"Count"}]}]},"function_name":"<MagicMock name='mock.lambda_context.function_name' id='268479004547392'>","service":"test-voc-api","ColdStart":[1.0]}
{"level":"INFO","location":"run_agent:752","message":"Agent run started","timestamp":"2026-12-08 12:00:00,606+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='268479004547392'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='268479004547728'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='268479004548064'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='268479004548400'>","agent_id":"ag_bbc4e3114d14","run_id":"ar_01a255866454bb97ecba","trigger":"manual","workspace_id":"DEPLOYMENT"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-08 12:00:00,606+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='268479004547392'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='268479004548064'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='268479004548400'>","cpu_ms":16.0,"wall_ms":16.0,"cpu_pct_of_allocation":691.0,"workspace_id":"DEPLOYMENT"}
------------------------------ Captured log call -------------------------------
INFO     test-voc-api:agents_handler.py:598 Agent created
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
INFO     test-voc-api:agents_handler.py:752 Agent run started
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

============================== 1 passed in 0.71s ===============================
```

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

============================== 1 passed in 0.81s ===============================
```

## Reasons

`test_run_now_of_an_ownerless_agent_is_refused`: as its name says. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 07:0x and 10:2x (12-08) lines and voc-eval's B2a in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: train 29's frozen sha (e1b8b3850): the entry moved with r2a and r2b's edits to the agents' files its test reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 29's frozen sha (e1b8b3850) with voc-lead's landing fix staged (tree 43c81783), taken for voc-eval (the Mac's 16:06 split, voc-eval's t29_part2.json): the entry moved with the train's edits to the files its test reads; the verdict's own Break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
