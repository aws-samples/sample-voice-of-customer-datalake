---
item: 7.462.00
test: voc-datalake/lambda/api/test/test_agents_owner_first.py::TestTurningOnAnOwnerlessAgent::test_turning_it_on_makes_the_administrator_its_owner[enable]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_agents_owner_first.py::TestTurningOnAnOwnerlessAgent::test_turning_it_on_makes_the_administrator_its_owner[enable]'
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
_ TestTurningOnAnOwnerlessAgent.test_turning_it_on_makes_the_administrator_its_owner[enable] _
voc-datalake/lambda/api/test/test_agents_owner_first.py:49: in test_turning_it_on_makes_the_administrator_its_owner
    assert (status, body['agent']['enabled'], body['agent']['owner_sub']) == (200, True, ADMIN)
E   AssertionError: assert (200, True, None) == (200, True, 'admin-sub')
E     
E     At index 2 diff: None != 'admin-sub'
E     Use -v to get more diff
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"create_agent:598","message":"Agent created","timestamp":"2026-12-08 12:00:00,569+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='271138301270672'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='271138301271008'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='271138301271344'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='271138301271680'>","agent_id":"ag_91d9d18278f6","workspace_id":"DEPLOYMENT"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-08 12:00:00,570+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='271138301270672'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='271138301271344'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='271138301271680'>","cpu_ms":11.0,"wall_ms":11.0,"cpu_pct_of_allocation":691.0,"workspace_id":"DEPLOYMENT"}
{"_aws":{"Timestamp":1796731200570,"CloudWatchMetrics":[{"Namespace":"VoC","Dimensions":[["function_name","service"]],"Metrics":[{"Name":"ColdStart","Unit":"Count"}]}]},"function_name":"<MagicMock name='mock.lambda_context.function_name' id='271138301270672'>","service":"test-voc-api","ColdStart":[1.0]}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-08 12:00:00,582+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='271138301270672'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='271138301271344'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='271138301271680'>","cpu_ms":8.2,"wall_ms":8.2,"cpu_pct_of_allocation":691.0,"workspace_id":"DEPLOYMENT"}
------------------------------ Captured log call -------------------------------
INFO     test-voc-api:agents_handler.py:598 Agent created
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_agents_owner_first.py::TestTurningOnAnOwnerlessAgent::test_turning_it_on_makes_the_administrator_its_owner[enable]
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

============================== 1 passed in 0.68s ===============================
```

## Reasons

`test_turning_it_on_makes_the_administrator_its_owner`: as its name says. This case: `enable`. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (4 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 07:0x and 10:2x (12-08) lines and voc-eval's B2a in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: train 29's frozen sha (e1b8b3850): the entry moved with r2a and r2b's edits to the agents' files its test reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 29's frozen sha (e1b8b3850) with voc-lead's landing fix staged (tree 43c81783), taken for voc-eval (the Mac's 16:06 split, voc-eval's t29_part2.json): the entry moved with the train's edits to the files its test reads; the verdict's own Break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
