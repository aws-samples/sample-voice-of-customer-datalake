---
item: 7.470.00
test: voc-datalake/lambda/api/test/test_agents_workspace.py::TestRunsInTheEngineeringScopesWorkspace::test_another_workspace_keeps_its_refusal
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_agents_workspace.py::TestRunsInTheEngineeringScopesWorkspace::test_another_workspace_keeps_its_refusal
```

## Break

In `voc-datalake/lambda/api/agents_handler.py`, `if context is not None and not runs_in(scope_of(context)):` became `if False:  # voc-eval3 break`. In my scratch tree at train 29's frozen sha (e1b8b3850, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/api/agents_handler.py b/voc-datalake/lambda/api/agents_handler.py
index a0c77caec..91240e109 100644
--- a/voc-datalake/lambda/api/agents_handler.py
+++ b/voc-datalake/lambda/api/agents_handler.py
@@ -265,7 +265,7 @@ def _admin(caller: Caller, context: WorkspaceContext | None) -> bool:
 def _refuse_runs_in_workspace(context: WorkspaceContext | None) -> None:
     """409 in a workspace for anything that would turn an agent on or touch a run (before any write), but the one
     workspace a run may be in (shared/agent_runs_scope.py ``runs_in``, 3g3-r2a: default's, the engineering scope)."""
-    if context is not None and not runs_in(scope_of(context)):
+    if False:  # voc-eval3 break
         raise ConflictError(RUNS_NOT_IN_WORKSPACE, code=RUNS_NOT_IN_WORKSPACE_CODE)
 
 
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_ TestRunsInTheEngineeringScopesWorkspace.test_another_workspace_keeps_its_refusal _
voc-datalake/lambda/api/test/test_agents_workspace.py:341: in test_another_workspace_keeps_its_refusal
    assert (status, answer['code']) == (409, 'runs_not_in_workspace')
                    ^^^^^^^^^^^^^^
E   KeyError: 'code'

FAILED voc-datalake/lambda/api/test/test_agents_workspace.py::TestRunsInTheEngineeringScopesWorkspace::test_another_workspace_keeps_its_refusal
========================= 5 failed, 24 passed in 4.10s =========================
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

## Reasons

`test_another_workspace_keeps_its_refusal`: as its name says. Real path: the agents' run store, the Agents API through its handler, the conductor's and the runtime's scope gates, over moto's tables (Step Functions a stand-in); nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (5 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 15:2x (12-08) line in voc-lead.md) and run again here.
