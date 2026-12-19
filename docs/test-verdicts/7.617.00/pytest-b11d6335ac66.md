---
item: 7.617.00
test: voc-datalake/lambda/api/test/test_agents_engineering_judgement_fable.py::test_readiness_names_the_listed_fable_a_kiro_seat_runs_with_the_setting_on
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

A workspace's product agents run in it, each run reading its own workspace and acting as its owner, woken by a registry of the workspaces with an agent on. Fable 5.2's price is read from the AWS Pric…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_agents_engineering_judgement_fable.py::test_readiness_names_the_listed_fable_a_kiro_seat_runs_with_the_setting_on
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (243444ff4 with every 7.617.00 hand-over through the 18:49 Kiro pins applied, unstaged) at 243444ff4c3751aeb0bdd501a5eb4e780fb693d0 (tree bdd6e0f8), the gate's own pinned command. The author's tree was not edited.

## Break

The Agents API's readiness never reads the stored Kiro key's listed models. In the scratch tree:

```diff
--- a/voc-datalake/lambda/api/agents_handler.py
+++ b/voc-datalake/lambda/api/agents_handler.py
@@ -2084,1 +2084,1 @@
-        return list(engineering_kiro_key.stored_listing(_agents_table())['models'])
+        return []
```

## Red

```
__ test_readiness_names_the_listed_fable_a_kiro_seat_runs_with_the_setting_on __
<scratch>/voc-datalake/lambda/api/test/test_agents_engineering_judgement_fable.py:169: in test_readiness_names_the_listed_fable_a_kiro_seat_runs_with_the_setting_on
    assert agents_handler._readiness_settings().judgement_kiro == {'hunter': 'claude-fable-5.2'}
E   AssertionError: assert {} == {'hunter': 'claude-fable-5.2'}
E     
E     Right contains 1 more item:
E     {'hunter': 'claude-fable-5.2'}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_agents_engineering_judgement_fable.py::test_readiness_names_the_listed_fable_a_kiro_seat_runs_with_the_setting_on
============================== 1 failed in 2.05s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_agents_engineering_judgement_fable.py::test_readiness_names_the_listed_fable_a_kiro_seat_runs_with_the_setting_on
============================== 1 passed in 2.02s ===============================
```

```
============================== 1 passed in 2.02s ===============================
```

```
============================== 1 passed in 2.06s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.617.00 (a workspace's product agents run in it)'s rules, the one the break above breaks (the Agents API's readiness never reads the stored Kiro key's listed models).
- **real_path**: it drives the product's own code (agents_handler.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion or expectation fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
