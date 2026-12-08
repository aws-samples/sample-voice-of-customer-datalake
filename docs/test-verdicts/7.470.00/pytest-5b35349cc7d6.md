---
item: 7.470.00
test: voc-datalake/lambda/api/test/test_agents_workspace.py::TestRunsInTheEngineeringScopesWorkspace::test_a_second_run_now_there_is_refused_as_busy_read_in_its_own_keys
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_agents_workspace.py::TestRunsInTheEngineeringScopesWorkspace::test_a_second_run_now_there_is_refused_as_busy_read_in_its_own_keys
```

## Break

In `voc-datalake/lambda/api/agents_handler.py`, `raise _run_refused(agent_id, RUN_IN_PROGRESS, context=context)` became `raise _run_refused(agent_id, RUN_IN_PROGRESS)  # voc-eval3 break`. In my scratch tree at train 29's frozen sha (e1b8b3850, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/api/agents_handler.py b/voc-datalake/lambda/api/agents_handler.py
index a0c77caec..76a0bb76d 100644
--- a/voc-datalake/lambda/api/agents_handler.py
+++ b/voc-datalake/lambda/api/agents_handler.py
@@ -747,7 +747,7 @@ def run_agent(agent_id: str):
         workflow_revision=store.plain(workflow.get('revision')) or 1, workspace=_scope(context),
     ), now=now)
     if run is None:
-        raise _run_refused(agent_id, RUN_IN_PROGRESS, context=context)
+        raise _run_refused(agent_id, RUN_IN_PROGRESS)  # voc-eval3 break
     run = store.launch_run(table, run, now=now)
     logger.info('Agent run started', extra={'agent_id': agent_id, 'run_id': run['run_id'], 'trigger': 'manual'})
     return _json(202, {'run': store.run_view(run)})
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_ TestRunsInTheEngineeringScopesWorkspace.test_a_second_run_now_there_is_refused_as_busy_read_in_its_own_keys _
voc-datalake/lambda/api/test/test_agents_workspace.py:245: in test_a_second_run_now_there_is_refused_as_busy_read_in_its_own_keys
    assert (first, status, answer['error']) == (202, 409, agents_handler.RUN_IN_PROGRESS)
E   AssertionError: assert (202, 404, 'Agent not found') == (202, 409, 'T... in progress')
E     
E     At index 1 diff: 404 != 409
E     Use -v to get more diff

FAILED voc-datalake/lambda/api/test/test_agents_workspace.py::TestRunsInTheEngineeringScopesWorkspace::test_a_second_run_now_there_is_refused_as_busy_read_in_its_own_keys
========================= 1 failed, 28 passed in 4.08s =========================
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

============================== 1 passed in 0.68s ===============================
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

## Reasons

The run lock's refusal reads the agent again (7.462.00 ``_run_refused``) in the run's workspace: the busy 409, never the 404 of the deployment's rows, where the agent is not. Real path: the agents' run store, the Agents API through its handler, the conductor's and the runtime's scope gates, over moto's tables (Step Functions a stand-in); nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 15:2x (12-08) line in voc-lead.md) and run again here.
