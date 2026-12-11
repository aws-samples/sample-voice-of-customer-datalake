---
item: 7.470.00
test: voc-datalake/lambda/api/test/test_agents_workspace.py::TestRunsInTheEngineeringScopesWorkspace::test_a_copied_run_is_cancelled_in_the_workspace
digest: 70d4d2b188dd02549856d4e19fea159a2563742f705a6eadbf4a9a53e0376176
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-l/author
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
voc-datalake/lambda/api/test/test_agents_workspace.py:345: in test_a_copied_run_is_cancelled_in_the_workspace
    assert rows[original['pk'], original['sk']] == original
E   AssertionError: assert {'pk': 'AGENT...8ff62b3', ...} == {'pk': 'AGENT...8ff62b3', ...}
E     
E     Omitting 4 identical items, use -vv to show
E     Differing items:
E     {'status': 'cancelled'} != {'status': 'running'}
E     Left contains 2 more items:
E     {'event_seq': Decimal('1'), 'finished_at': '2026-12-11T12:00:00+00:00'}
E     Use -v to get more diff
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"create_agent:603","message":"Agent created","timestamp":"2026-12-11 12:00:00,618+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='270405357366176'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='270405357366512'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='270405357366848'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='270405357367184'>","agent_id":"ag_e0f3b8ff62b3","workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-11 12:00:00,620+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='270405357366176'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='270405357366848'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='270405357367184'>","cpu_ms":16.6,"wall_ms":16.6,"cpu_pct_of_allocation":691.0,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"_aws":{"Timestamp":1796990400620,"CloudWatchMetrics":[{"Namespace":"VoC","Dimensions":[["function_name","service"]],"Metrics":[{"Name":"ColdStart","Unit":"Count"}]}]},"function_name":"<MagicMock name='mock.lambda_context.function_name' id='270405357366176'>","service":"test-voc-api","ColdStart":[1.0]}
{"level":"INFO","location":"release_lock:1595","message":"Agent lock already held by another run","timestamp":"2026-12-11 12:00:00,639+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='270405357366176'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='270405357366512'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='270405357366848'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='270405357367184'>","agent_id":"ag_e0f3b8ff62b3","run_id":"ar_019a2b3c4d5e0123","workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"cancel_run:948","message":"Agent run cancelled","timestamp":"2026-12-11 12:00:00,642+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='270405357366176'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='270405357366512'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='270405357366848'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='270405357367184'>","agent_id":"ag_e0f3b8ff62b3","run_id":"ar_019a2b3c4d5e0123","workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-11 12:00:00,643+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='270405357366176'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='270405357366848'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='270405357367184'>","cpu_ms":20.6,"wall_ms":20.6,"cpu_pct_of_allocation":691.0,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
------------------------------ Captured log call -------------------------------
INFO     test-voc-api:agents_handler.py:603 Agent created
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
INFO     test-voc-api:agents_store.py:1595 Agent lock already held by another run
INFO     test-voc-api:agents_handler.py:948 Agent run cancelled
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_agents_workspace.py::TestRunsInTheEngineeringScopesWorkspace::test_a_copied_run_is_cancelled_in_the_workspace
============================== 1 failed in 0.82s ===============================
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

============================== 1 passed in 0.81s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_agents_workspace.py .                  [100%]

============================== 1 passed in 0.72s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_agents_workspace.py .                  [100%]

============================== 1 passed in 0.77s ===============================
```

## Reasons

`test_a_copied_run_is_cancelled_in_the_workspace`: as its name says. Real path: the agents' run store, the Agents API through its handler, the conductor's and the runtime's scope gates, over moto's tables (Step Functions a stand-in); nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 15:2x (12-08) line in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: train 32's frozen sha (07e3d7e4e, nothing staged): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 35's frozen sha (033a5de5f) with voc-lead's landing fix staged (tree 44e0391e): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
