---
item: 7.470.00
test: voc-datalake/lambda/api/test/test_agents_workspace.py::TestRunsInTheEngineeringScopesWorkspace::test_a_copied_run_is_decided_in_the_workspace_and_never_on_the_deployments_row[stop-completed]
digest: c5514ef5db957a30c4e76db5949908086c762f12047fc703e0b2d9640d025993
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-l/author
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

The test file run on this break; its section, red at its own assertion:

```
_ TestRunsInTheEngineeringScopesWorkspace.test_a_copied_run_is_decided_in_the_workspace_and_never_on_the_deployments_row[stop-completed] _
voc-datalake/lambda/api/test/test_agents_workspace.py:296: in test_a_copied_run_is_decided_in_the_workspace_and_never_on_the_deployments_row
    assert rows[original['pk'], original['sk']] == original
E   AssertionError: assert {'pk': 'AGENT...afddf8d', ...} == {'pk': 'AGENT...afddf8d', ...}
E     
E     Omitting 7 identical items, use -vv to show
E     Differing items:
E     {'status': 'completed'} != {'status': 'needs_human'}
E     Left contains 2 more items:
E     {'decision': {'at': '2026-12-08T12:00:03+00:00',
E                   'by_sub': 'sub-wendy',...
E     
E     ...Full output truncated, use '-vv' to show

FAILED voc-datalake/lambda/api/test/test_agents_workspace.py::TestRunsInTheEngineeringScopesWorkspace::test_a_copied_run_is_decided_in_the_workspace_and_never_on_the_deployments_row[stop-completed]
========================= 2 failed, 27 passed in 4.80s =========================
```

## Green

Three runs of the command above after restoring the file (`cmp` equal to the evaluated copy), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_agents_workspace.py .                  [100%]

============================== 1 passed in 0.65s ===============================
```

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

============================== 1 passed in 0.65s ===============================
```

## Reasons

M2's copy of a deployment run (7.433.00) names no ``workspace_id``: it is still decided in the scope it was read in, its resume stamped with the workspace and its execution naming it; the deployment's own row (the copy's original) is never touched. This case: `stop-completed`. Real path: the agents' run store, the Agents API through its handler, the conductor's and the runtime's scope gates, over moto's tables (Step Functions a stand-in); nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 15:2x (12-08) line in voc-lead.md) and run again here.
