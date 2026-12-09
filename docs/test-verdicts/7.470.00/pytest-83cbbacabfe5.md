---
item: 7.470.00
test: voc-datalake/lambda/api/test/test_agents_workspace.py::TestRunsInTheEngineeringScopesWorkspace::test_a_copied_run_is_cancelled_in_the_workspace
digest: 7f549381e499d79b1b2fee958dc93e278b89e89686f724ce1d455d23b8cc9bef
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-l/author
sha: 07e3d7e4e7f261809d503767955457a370dd4239
tree: dac327d677bc536736b42a70f0c6da6edd83d7b7
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3g3-r2a: a run of default's agent in default's workspace, started, cancelled and decided by a person (the Mac's 22:08: 3g3-r in the one-scope shape).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_agents_workspace.py::TestRunsInTheEngineeringScopesWorkspace::test_a_copied_run_is_cancelled_in_the_workspace
```

## Break

In `voc-datalake/lambda/api/agents_handler.py`, `table, now, workspace = _agents_table(), store.utc_now(), _scope(context)` became `table, now, workspace = _agents_table(), store.utc_now(), store.run_workspace(run)  # voc-eval3 break`. In my scratch tree at train 29's frozen sha (e1b8b3850, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/api/agents_handler.py b/voc-datalake/lambda/api/agents_handler.py
index a0c77caec..bcdd90f2e 100644
--- a/voc-datalake/lambda/api/agents_handler.py
+++ b/voc-datalake/lambda/api/agents_handler.py
@@ -922,7 +922,7 @@ def cancel_run(agent_id: str, run_id: str):
     if run.get('kind') == store.RUN_KIND_ENGINEERING:
         # (its run monitor's Stop ends the engineering run; the heartbeat then ends this one)
         raise ConflictError(STOP_FROM_MONITOR)
-    table, now, workspace = _agents_table(), store.utc_now(), _scope(context)
+    table, now, workspace = _agents_table(), store.utc_now(), store.run_workspace(run)  # voc-eval3 break
     cancelled = store.finish_run(table, agent_id, run_id, store.RUN_CANCELLED, now=now, workspace=workspace)
     if cancelled is None:
         raise ConflictError('This run has already finished')
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_ TestRunsInTheEngineeringScopesWorkspace.test_a_copied_run_is_cancelled_in_the_workspace _
voc-datalake/lambda/api/test/test_agents_workspace.py:330: in test_a_copied_run_is_cancelled_in_the_workspace
    assert rows[original['pk'], original['sk']] == original
E   AssertionError: assert {'pk': 'AGENT...8bc2a79', ...} == {'pk': 'AGENT...8bc2a79', ...}
E     
E     Omitting 4 identical items, use -vv to show
E     Differing items:
E     {'status': 'cancelled'} != {'status': 'running'}
E     Left contains 2 more items:
E     {'event_seq': Decimal('1'), 'finished_at': '2026-12-09T12:00:00+00:00'}
E     Use -v to get more diff
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"create_agent:603","message":"Agent created","timestamp":"2026-12-09 12:00:00,571+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='263054691097904'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='263054691098240'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='263054691098576'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='263054691098912'>","agent_id":"ag_4c7008bc2a79","workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-09 12:00:00,572+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='263054691097904'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='263054691098576'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='263054691098912'>","cpu_ms":14.2,"wall_ms":14.2,"cpu_pct_of_allocation":691.0,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"_aws":{"Timestamp":1796817600573,"CloudWatchMetrics":[{"Namespace":"VoC","Dimensions":[["function_name","service"]],"Metrics":[{"Name":"ColdStart","Unit":"Count"}]}]},"function_name":"<MagicMock name='mock.lambda_context.function_name' id='263054691097904'>","service":"test-voc-api","ColdStart":[1.0]}
{"level":"INFO","location":"release_lock:1595","message":"Agent lock already held by another run","timestamp":"2026-12-09 12:00:00,587+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='263054691097904'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='263054691098240'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='263054691098576'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='263054691098912'>","agent_id":"ag_4c7008bc2a79","run_id":"ar_019a2b3c4d5e0123","workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"cancel_run:946","message":"Agent run cancelled","timestamp":"2026-12-09 12:00:00,590+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='263054691097904'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='263054691098240'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='263054691098576'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='263054691098912'>","agent_id":"ag_4c7008bc2a79","run_id":"ar_019a2b3c4d5e0123","workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-09 12:00:00,590+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='263054691097904'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='263054691098576'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='263054691098912'>","cpu_ms":15.8,"wall_ms":15.8,"cpu_pct_of_allocation":691.0,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
------------------------------ Captured log call -------------------------------
INFO     test-voc-api:agents_handler.py:603 Agent created
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
INFO     test-voc-api:agents_store.py:1595 Agent lock already held by another run
INFO     test-voc-api:agents_handler.py:946 Agent run cancelled
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_agents_workspace.py::TestRunsInTheEngineeringScopesWorkspace::test_a_copied_run_is_cancelled_in_the_workspace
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

voc-datalake/lambda/api/test/test_agents_workspace.py .                  [100%]

============================== 1 passed in 0.70s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_agents_workspace.py .                  [100%]

============================== 1 passed in 0.67s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_agents_workspace.py .                  [100%]

============================== 1 passed in 0.66s ===============================
```

## Reasons

`test_a_copied_run_is_cancelled_in_the_workspace`: as its name says. Real path: the agents' run store, the Agents API through its handler, the conductor's and the runtime's scope gates, over moto's tables (Step Functions a stand-in); nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 15:2x (12-08) line in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: train 32's frozen sha (07e3d7e4e, nothing staged): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
