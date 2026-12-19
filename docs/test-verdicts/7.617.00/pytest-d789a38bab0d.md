---
item: 7.617.00
test: voc-datalake/lambda/api/test/test_agents_engineering_judgement_fable.py::test_readiness_reads_the_models_the_setting_makes_the_seats_run
digest: 8bd388771410a2adcad9c62a42a464e56328ce93f7ab3d61ca4a0771374a4e07
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g
sha: 243444ff4c3751aeb0bdd501a5eb4e780fb693d0
tree: bdd6e0f86e8b77a439aa031a0ba17b4dc518d3d2
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item



## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_agents_engineering_judgement_fable.py::test_readiness_reads_the_models_the_setting_makes_the_seats_run
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (243444ff4 with the readiness fix v2 applied, unstaged) at 243444ff4c3751aeb0bdd501a5eb4e780fb693d0 (tree bdd6e0f8), the gate's own pinned command. The author's tree was not edited.

## Break

The Agents API's readiness passes no judgement setting. In the scratch tree:

```diff
--- a/voc-datalake/lambda/api/agents_handler.py
+++ b/voc-datalake/lambda/api/agents_handler.py
@@ -2066,1 +2066,1 @@
-                                     deployment_choices(stored), env=env, judgement=judgement,
+                                     deployment_choices(stored), env=env, judgement=None,
```

## Red

```
_______ test_readiness_reads_the_models_the_setting_makes_the_seats_run ________
<scratch>/voc-datalake/lambda/api/test/test_agents_engineering_judgement_fable.py:146: in test_readiness_reads_the_models_the_setting_makes_the_seats_run
    assert ({seat: on[seat] for seat in SEATS if seat in on}, [seat for seat in SEATS if off.get(seat) == FABLE]) == (
E   AssertionError: assert ({'commit-rev...-5', ...}, []) == ({'commit-rev...-2', ...}, [])
E     
E     At index 0 diff: {'commit-reviewer': 'global.anthropic.claude-opus-5-5', 'hunter': 'global.anthropic.claude-opus-5-5', 'final-go': 'global.anthropic.claude-opus-5-5', 'pr-reviewer': 'global.anthropic.claude-opus-5-5', 'plan-reviewer': 'global.anthropic.claude-opus-5-5', 'coordinator': 'global.anthropic.claude-opus-5-5'} != {'commit-reviewer': 'global.anthropic.claude-fable-5-2', 'hunter': 'global.anthropic.claude-fable-5-2', 'final-go': 'global.anthropic.claude-fable-5-2', 'pr-reviewer': 'global.anthropic.claude-fable-5-2', 'plan-reviewer': 'global.anthropic.claude-fabl...
E     
E     ...Full output truncated, use '-vv' to show
FAILED <scratch>/voc-datalake/lambda/api/test/test_agents_engineering_judgement_fable.py::test_readiness_reads_the_models_the_setting_makes_the_seats_run
============================== 1 failed in 2.24s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_agents_engineering_judgement_fable.py::test_readiness_reads_the_models_the_setting_makes_the_seats_run
============================== 1 passed in 2.13s ===============================
```

```
============================== 1 passed in 2.18s ===============================
```

```
============================== 1 passed in 2.18s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.617.00 (readiness and the judgement seats' Fable setting)'s rules, the one the break above breaks (the Agents API's readiness passes no judgement setting).
- **real_path**: it drives the product's own code (agents_handler.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Refitted** by voc-eval2/1 at 243444ff4: the Break above is the earlier one's rule on the code as 7.617.00 left it (the same rule (readiness passes no judgement setting), on the call as the 18:41 hand-over split it (it now also passes the listed models), so the old hunk no longer matched); the earlier diff no longer placed.
- **Judged again** by voc-eval2/1 on tree bdd6e0f8 at 243444ff4c3751aeb0bdd501a5eb4e780fb693d0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
