---
item: 7.470.00
test: voc-datalake/lambda/shared/test/test_conductor_run_claims_pin.py::test_the_conductors_claims_name_the_runs_bound_scope_and_both_gates_check_it
digest: a3e7a9fddd6c222fa71e8acd9c1ba2a03634ea029a3d5d6c106e1f668448f628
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_conductor_run_claims_pin.py::test_the_conductors_claims_name_the_runs_bound_scope_and_both_gates_check_it
```

## Break

In `voc-datalake/lambda/agents/conductor/handler.py`, `remaining, resolved = pins.resolve_addressed(principal.agent_claims(agent, workspace=store.bound_scope()),` became `remaining, resolved = pins.resolve_addressed(principal.agent_claims(agent, workspace=None),  # voc-eval3 break`. In my scratch tree at train 29's frozen sha (e1b8b3850, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/agents/conductor/handler.py b/voc-datalake/lambda/agents/conductor/handler.py
index 41fe1d65e..062694e6b 100644
--- a/voc-datalake/lambda/agents/conductor/handler.py
+++ b/voc-datalake/lambda/agents/conductor/handler.py
@@ -299,7 +299,7 @@ def _resolve_reviewed_pins(agent: dict, run_id: str, node: Node, outcome: Any, c
     """
     if not pins.addressed_groups(context) or not pins.passed_prototype_review(node.type, outcome, context):
         return context
-    remaining, resolved = pins.resolve_addressed(principal.agent_claims(agent, workspace=store.bound_scope()),
+    remaining, resolved = pins.resolve_addressed(principal.agent_claims(agent, workspace=None),  # voc-eval3 break
                                                  context)
     if resolved:
         store.append_event(agent['agent_id'], run_id, 'decision',
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_ test_the_conductors_claims_name_the_runs_bound_scope_and_both_gates_check_it _
voc-datalake/lambda/shared/test/test_conductor_run_claims_pin.py:71: in test_the_conductors_claims_name_the_runs_bound_scope_and_both_gates_check_it
    assert held == {
E   AssertionError: assert {'two claims ...e': True, ...} == {'two claims ...e': True, ...}
E     
E     Omitting 5 identical items, use -vv to show
E     Differing items:
E     {'resolve names the bound scope': [False]} != {'resolve names the bound scope': [True]}
E     Use -v to get more diff

FAILED voc-datalake/lambda/shared/test/test_conductor_run_claims_pin.py::test_the_conductors_claims_name_the_runs_bound_scope_and_both_gates_check_it
========================= 1 failed, 1 passed in 0.37s ==========================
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

voc-datalake/lambda/shared/test/test_conductor_run_claims_pin.py .       [100%]

============================== 1 passed in 0.32s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_conductor_run_claims_pin.py .       [100%]

============================== 1 passed in 0.32s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_conductor_run_claims_pin.py .       [100%]

============================== 1 passed in 0.32s ===============================
```

## Reasons

`test_the_conductors_claims_name_the_runs_bound_scope_and_both_gates_check_it`: as its name says. Real path: the agents' run store, the Agents API through its handler, the conductor's and the runtime's scope gates, over moto's tables (Step Functions a stand-in); nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 15:2x (12-08) line in voc-lead.md) and run again here.
