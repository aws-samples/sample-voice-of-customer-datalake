---
item: 7.472.00
test: voc-datalake/lambda/agents/test/test_plan_waits_agent_run.py::test_another_workspace_s_plan_still_fails_the_wait_without_a_read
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/agents/test/test_plan_waits_agent_run.py::test_another_workspace_s_plan_still_fails_the_wait_without_a_read
```

## Break

In `voc-datalake/lambda/agents/conductor/plan_decide.py`, `return not runs_in(scope_from_message(state.meta))` became `return False  # voc-eval3 break`. In my scratch tree at train 29's frozen sha (e1b8b3850, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/agents/conductor/plan_decide.py b/voc-datalake/lambda/agents/conductor/plan_decide.py
index f6553f0b1..fc3adcd56 100644
--- a/voc-datalake/lambda/agents/conductor/plan_decide.py
+++ b/voc-datalake/lambda/agents/conductor/plan_decide.py
@@ -93,7 +93,7 @@ def _runs_wait_refused(state: PlanState, wait: Mapping[str, Any]) -> bool:
     if wait.get('for') not in plan_waits.DEPLOYMENT_ONLY_KINDS or WORKSPACE_FIELD not in state.meta:
         return False
     try:
-        return not runs_in(scope_from_message(state.meta))
+        return False  # voc-eval3 break
     except ValueError:
         return True
 
```

## Red

The test file run on this break; its section, red at its own assertion:

```
______ test_another_workspace_s_plan_still_fails_the_wait_without_a_read _______
voc-datalake/lambda/agents/test/test_plan_waits_agent_run.py:121: in test_another_workspace_s_plan_still_fails_the_wait_without_a_read
    assert plan_decide._poll_wait(_workspace_wait_state(), 's2') is True
E   AssertionError: assert False is True
E    +  where False = <function _poll_wait at 0xf2ae113ffed0>(PlanState(meta={'plan_id': 'pl_000000000001', 'workspace_id': 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'}, rows={'s1': {'status':...', 'timeout_minutes': 30}}}, order=['s1', 's2'], now=datetime.datetime(2026, 3, 2, 9, 1, tzinfo=datetime.timezone.utc)), 's2')
E    +    where <function _poll_wait at 0xf2ae113ffed0> = plan_decide._poll_wait
E    +    and   PlanState(meta={'plan_id': 'pl_000000000001', 'workspace_id': 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'}, rows={'s1': {'status':...', 'timeout_minutes': 30}}}, order=['s1', 's2'], now=datetime.datetime(2026, 3, 2, 9, 1, tzinfo=datetime.timezone.utc)) = _workspace_wait_state()

FAILED voc-datalake/lambda/agents/test/test_plan_waits_agent_run.py::test_another_workspace_s_plan_still_fails_the_wait_without_a_read
========================= 2 failed, 16 passed in 1.09s =========================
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

============================== 1 passed in 0.14s ===============================
```

## Reasons

`test_another_workspace_s_plan_still_fails_the_wait_without_a_read`: as its name says. Real path: the plan conductor's wait (agents/conductor/plan_decide.py) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 15:2x (12-08) line in voc-lead.md) and run again here.
