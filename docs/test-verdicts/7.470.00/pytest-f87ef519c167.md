---
item: 7.470.00
test: voc-datalake/lambda/shared/test/test_conductor_run_claims_pin.py::test_the_conductors_claims_name_the_runs_bound_scope_and_both_gates_check_it
digest: 64755a64791a1747c6ac1909d08e4d4fafd0628152822f81fc4344905da570d0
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

The recorded break replayed on this tree; the test red at its own assertion:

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
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_conductor_run_claims_pin.py::test_the_conductors_claims_name_the_runs_bound_scope_and_both_gates_check_it
============================== 1 failed in 0.38s ===============================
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

voc-datalake/lambda/shared/test/test_conductor_run_claims_pin.py .       [100%]

============================== 1 passed in 0.37s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_conductor_run_claims_pin.py .       [100%]

============================== 1 passed in 0.37s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_conductor_run_claims_pin.py .       [100%]

============================== 1 passed in 0.35s ===============================
```

## Reasons

`test_the_conductors_claims_name_the_runs_bound_scope_and_both_gates_check_it`: as its name says. Real path: the agents' run store, the Agents API through its handler, the conductor's and the runtime's scope gates, over moto's tables (Step Functions a stand-in); nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 15:2x (12-08) line in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
