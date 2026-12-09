---
item: 7.470.00
test: voc-datalake/lambda/api/test/test_agents_workspace.py::TestRunsInTheEngineeringScopesWorkspace::test_a_copied_run_is_decided_in_the_workspace_and_never_on_the_deployments_row[stop-completed]
digest: 624fe6e6f2eb384c0a4d722ee19f1ee05d176eab1350b6c4f5c940107ab773e8
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-l/author
sha: 033a5de5f23453198658b1a67e68c0927a683bc3
tree: 44e0391e5d52fc5e99aaeffcb57b573e9ba9d5f9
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_agents_workspace.py::TestRunsInTheEngineeringScopesWorkspace::test_a_copied_run_is_decided_in_the_workspace_and_never_on_the_deployments_row[stop-completed]'
```

## Break

In `voc-datalake/lambda/api/agents_handler.py`, `workspace = _scope(context)` became `workspace = store.run_workspace(run)  # voc-eval3 break`. In my scratch tree at train 29's frozen sha (e1b8b3850, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/api/agents_handler.py b/voc-datalake/lambda/api/agents_handler.py
index a0c77caec..57606a769 100644
--- a/voc-datalake/lambda/api/agents_handler.py
+++ b/voc-datalake/lambda/api/agents_handler.py
@@ -967,7 +967,7 @@ def decide_run(agent_id: str, run_id: str):
         raise ValidationError(f"decision must be one of {', '.join(view['actions'])} for this run")
     table, now = _agents_table(), store.utc_now()
     record = agent_run_resume.decision_record(decision, note, username=caller.username, sub=caller.subject, now=now)
-    workspace = _scope(context)
+    workspace = store.run_workspace(run)  # voc-eval3 break
     if decision == agent_run_decisions.DECISION_STOP:
         updated = agent_run_resume.close_run(table, agent_id, run_id, record, workspace=workspace)
         if updated is None:
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_ TestRunsInTheEngineeringScopesWorkspace.test_a_copied_run_is_decided_in_the_workspace_and_never_on_the_deployments_row[stop-completed] _
voc-datalake/lambda/api/test/test_agents_workspace.py:326: in test_a_copied_run_is_decided_in_the_workspace_and_never_on_the_deployments_row
    assert rows[original['pk'], original['sk']] == original
E   AssertionError: assert {'pk': 'AGENT...043d003', ...} == {'pk': 'AGENT...043d003', ...}
E     
E     Omitting 7 identical items, use -vv to show
E     Differing items:
E     {'status': 'completed'} != {'status': 'needs_human'}
E     Left contains 2 more items:
E     {'decision': {'at': '2026-12-09T12:00:00+00:00',
E                   'by_sub': 'sub-wendy',...
E     
E     ...Full output truncated, use '-vv' to show
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"create_agent:603","message":"Agent created","timestamp":"2026-12-09 12:00:00,546+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='271799768194688'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='271799768195024'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='271799768195360'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='271799768195696'>","agent_id":"ag_5341a043d003","workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-09 12:00:00,547+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='271799768194688'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='271799768195360'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='271799768195696'>","cpu_ms":14.2,"wall_ms":14.2,"cpu_pct_of_allocation":691.0,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"_aws":{"Timestamp":1796817600547,"CloudWatchMetrics":[{"Namespace":"VoC","Dimensions":[["function_name","service"]],"Metrics":[{"Name":"ColdStart","Unit":"Count"}]}]},"function_name":"<MagicMock name='mock.lambda_context.function_name' id='271799768194688'>","service":"test-voc-api","ColdStart":[1.0]}
{"level":"INFO","location":"decide_run:995","message":"Agent run decided","timestamp":"2026-12-09 12:00:00,567+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='271799768194688'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='271799768195024'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='271799768195360'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='271799768195696'>","agent_id":"ag_5341a043d003","run_id":"ar_019a2b3c4d5e0123","decision":"stop","workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-09 12:00:00,567+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='271799768194688'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='271799768195360'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='271799768195696'>","cpu_ms":18.0,"wall_ms":18.0,"cpu_pct_of_allocation":691.0,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
------------------------------ Captured log call -------------------------------
INFO     test-voc-api:agents_handler.py:603 Agent created
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
INFO     test-voc-api:agents_handler.py:995 Agent run decided
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_agents_workspace.py::TestRunsInTheEngineeringScopesWorkspace::test_a_copied_run_is_decided_in_the_workspace_and_never_on_the_deployments_row[stop-completed]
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

voc-datalake/lambda/api/test/test_agents_workspace.py .                  [100%]

============================== 1 passed in 0.64s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_agents_workspace.py .                  [100%]

============================== 1 passed in 0.63s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_agents_workspace.py .                  [100%]

============================== 1 passed in 0.62s ===============================
```

## Reasons

M2's copy of a deployment run (7.433.00) names no ``workspace_id``: it is still decided in the scope it was read in, its resume stamped with the workspace and its execution naming it; the deployment's own row (the copy's original) is never touched. This case: `stop-completed`. Real path: the agents' run store, the Agents API through its handler, the conductor's and the runtime's scope gates, over moto's tables (Step Functions a stand-in); nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 15:2x (12-08) line in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: train 32's frozen sha (07e3d7e4e, nothing staged): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 35's frozen sha (033a5de5f) with voc-lead's landing fix staged (tree 44e0391e): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
