---
item: 7.470.00
test: voc-datalake/lambda/shared/test/test_agent_runs_scope.py::test_with_the_setting_only_the_scopes_own_workspace_is_allowed
digest: c18048f097fd04ca3e0b9137bfd62ba9c712b27141f0e845ea9745c68839524f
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_agent_runs_scope.py::test_with_the_setting_only_the_scopes_own_workspace_is_allowed
```

## Break

In `voc-datalake/lambda/shared/agent_runs_scope.py`, `return ENGINEERING_SCOPE != DEPLOYMENT_SCOPE and workspace.ws == ENGINEERING_SCOPE` became `return ENGINEERING_SCOPE != DEPLOYMENT_SCOPE  # voc-eval3 break`. In my scratch tree at train 29's frozen sha (e1b8b3850, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/agent_runs_scope.py b/voc-datalake/lambda/shared/agent_runs_scope.py
index 31810a0ed..b2a7ecafb 100644
--- a/voc-datalake/lambda/shared/agent_runs_scope.py
+++ b/voc-datalake/lambda/shared/agent_runs_scope.py
@@ -26,7 +26,7 @@ DEPLOYMENT_SCOPE: Final = 'default'
 
 def runs_in(workspace: WorkspaceScope) -> bool:
     """Whether an agent's run may be in ``workspace``: only the engineering scope's own workspace, once it is one."""
-    return ENGINEERING_SCOPE != DEPLOYMENT_SCOPE and workspace.ws == ENGINEERING_SCOPE
+    return ENGINEERING_SCOPE != DEPLOYMENT_SCOPE  # voc-eval3 break
 
 
 def runs_workspace() -> WorkspaceScope | None:
```

## Red

The test file run on this break; its section, red at its own assertion:

```
________ test_with_the_setting_only_the_scopes_own_workspace_is_allowed ________
voc-datalake/lambda/shared/test/test_agent_runs_scope.py:35: in test_with_the_setting_only_the_scopes_own_workspace_is_allowed
    with pytest.raises(NotPerWorkspaceError, match='Agent runs is not per workspace yet'):
         ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   Failed: DID NOT RAISE NotPerWorkspaceError

FAILED voc-datalake/lambda/shared/test/test_agent_runs_scope.py::test_with_the_setting_only_the_scopes_own_workspace_is_allowed
========================= 1 failed, 2 passed in 0.69s ==========================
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

voc-datalake/lambda/shared/test/test_agent_runs_scope.py .               [100%]

============================== 1 passed in 0.29s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_agent_runs_scope.py .               [100%]

============================== 1 passed in 0.29s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_agent_runs_scope.py .               [100%]

============================== 1 passed in 0.29s ===============================
```

## Reasons

`test_with_the_setting_only_the_scopes_own_workspace_is_allowed`: as its name says. Real path: the agents' run store, the Agents API through its handler, the conductor's and the runtime's scope gates, over moto's tables (Step Functions a stand-in); nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 15:2x (12-08) line in voc-lead.md) and run again here.
