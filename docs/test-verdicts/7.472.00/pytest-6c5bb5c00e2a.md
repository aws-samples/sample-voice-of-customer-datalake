---
item: 7.472.00
test: voc-datalake/lambda/agents/test/test_plan_waits_agent_run.py::test_a_plan_in_the_run_scopes_workspace_waits_on_its_run_there
digest: df99a725d6c8a8c0b742b6ed54a71b74aa25c46d953a49b782a69ff511e36365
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

3g3-r2c: a plan proposed and approved in default's workspace keeps its agent steps and waits on its agent's run there (on 7.471.00, r2b).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/agents/test/test_plan_waits_agent_run.py::test_a_plan_in_the_run_scopes_workspace_waits_on_its_run_there
```

## Break

(Refitted to the code as it is now, the same rule: the break's own line, on the code as train 31 left it (its context moved).) In `voc-datalake/lambda/agents/conductor/plan_decide.py`, `return scope_from_message(state.meta)` became `return None  # voc-eval3 break`. In my scratch tree at train 29's frozen sha (e1b8b3850, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/agents/conductor/plan_decide.py b/voc-datalake/lambda/agents/conductor/plan_decide.py
index 52ed57a40..ebcd1099f 100644
--- a/voc-datalake/lambda/agents/conductor/plan_decide.py
+++ b/voc-datalake/lambda/agents/conductor/plan_decide.py
@@ -80,7 +80,7 @@ def _wait_workspace(state: PlanState, wait: Mapping[str, Any]) -> WorkspaceScope
     if kind in plan_waits.RUN_SCOPE_KINDS and WORKSPACE_FIELD in state.meta:
         # An agent run (3g3-r2c): in the plan's workspace only when a run may be there (``_poll_wait`` refused any
         # other before this read).
-        return scope_from_message(state.meta)
+        return None  # voc-eval3 break
     if not in_workspace or WORKSPACE_FIELD not in state.meta:
         return None
     return scope_from_message(state.meta)
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
________ test_a_plan_in_the_run_scopes_workspace_waits_on_its_run_there ________
voc-datalake/lambda/agents/test/test_plan_waits_agent_run.py:122: in test_a_plan_in_the_run_scopes_workspace_waits_on_its_run_there
    assert plan_decide._poll_wait(state, 's2') is True
E   AssertionError: assert <MagicMock name='_fail()' id='270920835325904'> is True
E    +  where <MagicMock name='_fail()' id='270920835325904'> = <function _poll_wait at 0xf666ae6c2da0>(PlanState(meta={'plan_id': 'pl_000000000001', 'workspace_id': 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'}, rows={'s1': {'status':...', 'timeout_minutes': 30}}}, order=['s1', 's2'], now=datetime.datetime(2026, 3, 2, 9, 1, tzinfo=datetime.timezone.utc)), 's2')
E    +    where <function _poll_wait at 0xf666ae6c2da0> = plan_decide._poll_wait
=========================== short test summary info ============================
FAILED voc-datalake/lambda/agents/test/test_plan_waits_agent_run.py::test_a_plan_in_the_run_scopes_workspace_waits_on_its_run_there
============================== 1 failed in 0.32s ===============================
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

voc-datalake/lambda/agents/test/test_plan_waits_agent_run.py .           [100%]

============================== 1 passed in 0.29s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/agents/test/test_plan_waits_agent_run.py .           [100%]

============================== 1 passed in 0.29s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/agents/test/test_plan_waits_agent_run.py .           [100%]

============================== 1 passed in 0.29s ===============================
```

## Reasons

3g3-r2c: a plan approved in the one workspace a run may be in (the engineering scope's, default's id after the cut-over) polls its agent's run in that workspace's keys, never the deployment's. Real path: the plan conductor's wait (agents/conductor/plan_decide.py) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 15:2x (12-08) line in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: train 32's frozen sha (07e3d7e4e, nothing staged): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47's carry (688a5a0a4, voc-lead's carry log): not carried by m3-2-freeze; replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
