---
item: 7.607.00
test: voc-datalake/lambda/engineering/orchestration/test/test_orchestration_card_effort.py::test_a_card_naming_an_effort_outside_claudes_levels_fails_validation_saying_so
digest: f6352f5e48870b3560ed1a4748e5119496295618572943b2748c6f3f9758745e
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/3g3c
sha: 2038bc33e9628ea472cf609b529ced0d01eb6737
tree: 94c6cc19314370b60df82b6a76c1bcea497c79db
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The engineering model plan (the owner's item of 2026-12-14; train 61, voc-lead's 13:51 and 14:11).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/orchestration/test/test_orchestration_card_effort.py::test_a_card_naming_an_effort_outside_claudes_levels_fails_validation_saying_so
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 61, f2bcc5d58 (tree a3204a8a), the gate's own pinned command. The author's tree was not edited.

## Break

Validation no longer checks the cards against the agent-card schema, so a bad effort surfaces only as a compile error, without the card's path or the schema's words. In the scratch tree:

```diff
--- a/voc-datalake/lambda/engineering/orchestration/validate.py
+++ b/voc-datalake/lambda/engineering/orchestration/validate.py
@@ -124,2 +124,1 @@
-    found = [f'agents/{role}/agent.yaml: {error}' for role, card in sources.cards.items()
-             for error in errors('agent-card', card, sources.root)]
+    found: Problems = []  # voc-eval2 break
```

## Red

```
_ test_a_card_naming_an_effort_outside_claudes_levels_fails_validation_saying_so _
<scratch>/voc-datalake/lambda/engineering/orchestration/test/test_orchestration_card_effort.py:63: in test_a_card_naming_an_effort_outside_claudes_levels_fails_validation_saying_so
    assert [line for line in found if 'agents/builder/agent.yaml' in line and "'extreme' is not one of" in line], found
E   AssertionError: ['agents/builder/agent.yaml: names no Kiro main and backup (model.kiro: {main, backup})']
E   assert []
FAILED <scratch>/voc-datalake/lambda/engineering/orchestration/test/test_orchestration_card_effort.py::test_a_card_naming_an_effort_outside_claudes_levels_fails_validation_saying_so
============================== 1 failed in 1.53s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/orchestration/test/test_orchestration_card_effort.py::test_a_card_naming_an_effort_outside_claudes_levels_fails_validation_saying_so
============================== 1 passed in 1.53s ===============================
```

```
============================== 1 passed in 1.57s ===============================
```

```
============================== 1 passed in 1.56s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 61 (the engineering model plan and the plan check)'s rules, the one the break above breaks (validation no longer checks the cards against the agent-card schema, so a bad effort surfaces only as a compile error, without the card's path or the schema's words).
- **real_path**: it drives the product's own code (validate.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: The test's own assert on [line for line in found if 'agents/builder/agent.yaml' ... "'extreme' is not one of" ...] fails: the list is empty (found holds only 'compile: a skill's effort is one of ...').
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree 94c6cc19 at 2038bc33e9628ea472cf609b529ced0d01eb6737 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
