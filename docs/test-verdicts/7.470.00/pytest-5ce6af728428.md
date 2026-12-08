---
item: 7.470.00
test: voc-datalake/lambda/agents/test/test_state_machine_run_scope.py::TestTheEngineeringScopesWorkspace::test_the_conductor_binds_the_runs_workspace_first
digest: 79e4fb4a3a43781a871d5638358510c14f15a2fd9bb7b93675eb77d872ac76c0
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/agents/test/test_state_machine_run_scope.py::TestTheEngineeringScopesWorkspace::test_the_conductor_binds_the_runs_workspace_first
```

## Break

In `voc-datalake/lambda/agents/conductor/handler.py`, `store.bind_scope(run_scope(event_scope(event)))` became `run_scope(event_scope(event))  # voc-eval3 break: checked, not bound; store.bind_scope(None)`. In my scratch tree at train 29's frozen sha (e1b8b3850, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/agents/conductor/handler.py b/voc-datalake/lambda/agents/conductor/handler.py
index 41fe1d65e..39ebf5e50 100644
--- a/voc-datalake/lambda/agents/conductor/handler.py
+++ b/voc-datalake/lambda/agents/conductor/handler.py
@@ -489,7 +489,8 @@ def _scope_gate(event: dict, action: str) -> bool:
     and a plan's execution input never names a workspace (shared/plans_store.py ``launch_plan``), so its states
     always carry ``run_scope: {}``."""
     if action not in _FAILURE_RECORDERS:
-        store.bind_scope(run_scope(event_scope(event)))
+        run_scope(event_scope(event))  # voc-eval3 break: checked, not bound
+        store.bind_scope(None)
         return True
     named, workspace = _recorder_scope(event)
     store.bind_scope(_recorder_binding(workspace))
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_ TestTheEngineeringScopesWorkspace.test_the_conductor_binds_the_runs_workspace_first _
voc-datalake/lambda/agents/test/test_state_machine_run_scope.py:185: in test_the_conductor_binds_the_runs_workspace_first
    assert store.mock_calls == [call.bind_scope(WorkspaceScope(WS))]
E   AssertionError: assert [call.bind_scope(None)] == [call.bind_sc...Y4A5B6C7D8'))]
E     
E     At index 0 diff: call.bind_scope(None) != call.bind_scope(WorkspaceScope(ws='ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'))
E     Use -v to get more diff

FAILED voc-datalake/lambda/agents/test/test_state_machine_run_scope.py::TestTheEngineeringScopesWorkspace::test_the_conductor_binds_the_runs_workspace_first
========================= 1 failed, 39 passed in 0.32s =========================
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

voc-datalake/lambda/agents/test/test_state_machine_run_scope.py .        [100%]

============================== 1 passed in 0.19s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/agents/test/test_state_machine_run_scope.py .        [100%]

============================== 1 passed in 0.18s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/agents/test/test_state_machine_run_scope.py .        [100%]

============================== 1 passed in 0.18s ===============================
```

## Reasons

`test_the_conductor_binds_the_runs_workspace_first`: as its name says. Real path: the agents' run store, the Agents API through its handler, the conductor's and the runtime's scope gates, over moto's tables (Step Functions a stand-in); nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 15:2x (12-08) line in voc-lead.md) and run again here.
