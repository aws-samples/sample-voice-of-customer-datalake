---
item: 7.470.00
test: voc-datalake/lambda/api/test/test_agents_workspace.py::TestRunsInTheEngineeringScopesWorkspace::test_a_copied_run_is_cancelled_in_the_workspace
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

The test file run on this break; its section, red at its own assertion:

```
_ TestRunsInTheEngineeringScopesWorkspace.test_a_copied_run_is_cancelled_in_the_workspace _
voc-datalake/lambda/api/test/test_agents_workspace.py:315: in test_a_copied_run_is_cancelled_in_the_workspace
    assert rows[original['pk'], original['sk']] == original
E   AssertionError: assert {'pk': 'AGENT...bad0cd6', ...} == {'pk': 'AGENT...bad0cd6', ...}
E     
E     Omitting 4 identical items, use -vv to show
E     Differing items:
E     {'status': 'cancelled'} != {'status': 'running'}
E     Left contains 2 more items:
E     {'event_seq': Decimal('1'), 'finished_at': '2026-12-08T12:00:03+00:00'}
E     Use -v to get more diff

FAILED voc-datalake/lambda/api/test/test_agents_workspace.py::TestRunsInTheEngineeringScopesWorkspace::test_a_copied_run_is_cancelled_in_the_workspace
========================= 1 failed, 28 passed in 4.52s =========================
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
