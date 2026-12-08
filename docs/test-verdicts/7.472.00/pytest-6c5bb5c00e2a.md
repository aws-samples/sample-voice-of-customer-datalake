---
item: 7.472.00
test: voc-datalake/lambda/agents/test/test_plan_waits_agent_run.py::test_a_plan_in_the_run_scopes_workspace_waits_on_its_run_there
digest: 389baa2cf4774b7bb4f38e82a5e26f252796bcfd629cb34d8651a155c612946d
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

3g3-r2c: a plan proposed and approved in default's workspace keeps its agent steps and waits on its agent's run there (on 7.471.00, r2b).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/agents/test/test_plan_waits_agent_run.py::test_a_plan_in_the_run_scopes_workspace_waits_on_its_run_there
```

## Break

In `voc-datalake/lambda/agents/conductor/plan_decide.py`, `return scope_from_message(state.meta)` became `return None  # voc-eval3 break`. In my scratch tree at train 29's frozen sha (e1b8b3850, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/agents/conductor/plan_decide.py b/voc-datalake/lambda/agents/conductor/plan_decide.py
index f6553f0b1..cb52748a3 100644
--- a/voc-datalake/lambda/agents/conductor/plan_decide.py
+++ b/voc-datalake/lambda/agents/conductor/plan_decide.py
@@ -80,7 +80,7 @@ def _wait_workspace(state: PlanState, wait: Mapping[str, Any]) -> WorkspaceScope
     if kind in plan_waits.DEPLOYMENT_ONLY_KINDS and WORKSPACE_FIELD in state.meta:
         # An agent run (3g3-r2c): in the plan's workspace only when a run may be there (``_poll_wait`` refused any
         # other before this read).
-        return scope_from_message(state.meta)
+        return None  # voc-eval3 break
     if not in_workspace or WORKSPACE_FIELD not in state.meta:
         return None
     return scope_from_message(state.meta)
```

## Red

The test file run on this break; its section, red at its own assertion:

```
________ test_a_plan_in_the_run_scopes_workspace_waits_on_its_run_there ________
voc-datalake/lambda/agents/test/test_plan_waits_agent_run.py:115: in test_a_plan_in_the_run_scopes_workspace_waits_on_its_run_there
    assert polled.call_args.kwargs['workspace'] == WorkspaceScope('ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8')
E   AssertionError: assert None == WorkspaceScope(ws='ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8')
E    +  where WorkspaceScope(ws='ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8') = WorkspaceScope('ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8')

FAILED voc-datalake/lambda/agents/test/test_plan_waits_agent_run.py::test_a_plan_in_the_run_scopes_workspace_waits_on_its_run_there
========================= 1 failed, 17 passed in 1.11s =========================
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

voc-datalake/lambda/agents/test/test_plan_waits_agent_run.py .           [100%]

============================== 1 passed in 0.14s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/agents/test/test_plan_waits_agent_run.py .           [100%]

============================== 1 passed in 0.14s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/agents/test/test_plan_waits_agent_run.py .           [100%]

============================== 1 passed in 0.13s ===============================
```

## Reasons

3g3-r2c: a plan approved in the one workspace a run may be in (the engineering scope's, default's id after the cut-over) polls its agent's run in that workspace's keys, never the deployment's. Real path: the plan conductor's wait (agents/conductor/plan_decide.py) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 15:2x (12-08) line in voc-lead.md) and run again here.
