---
item: 7.615.00
test: voc-datalake/lambda/engineering/orchestration/test/test_orchestration_card_kiro.py::test_a_launchable_card_naming_no_kiro_defaults_fails_validation_saying_so
digest: 324871912b371fe84fb4e47e0d89ecc489c12972d57fbbcbf1b7a17c8a6f6a76
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g/author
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

The Kiro CLI harness, end to end: a deployment's Kiro key stored from the app (an SSM SecureString the API writes and never reads back), read only by a Kiro session under a policy of its own launch;…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/orchestration/test/test_orchestration_card_kiro.py::test_a_launchable_card_naming_no_kiro_defaults_fails_validation_saying_so
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (2038bc33e with 7.615.00 applied, unstaged) at 2038bc33e9628ea472cf609b529ced0d01eb6737 (tree 94c6cc19), the gate's own pinned command. The author's tree was not edited.

## Break

A card naming no Kiro defaults validated (my pre-judge's break t615d2 v2). In the scratch tree:

```diff
--- a/voc-datalake/lambda/engineering/orchestration/validate.py
+++ b/voc-datalake/lambda/engineering/orchestration/validate.py
@@ -204,1 +204,1 @@
-        return [f'{where}: names no Kiro main and backup (model.kiro: {{main, backup}})']
+        return []
```

## Red

```
__ test_a_launchable_card_naming_no_kiro_defaults_fails_validation_saying_so ___
<scratch>/voc-datalake/lambda/engineering/orchestration/test/test_orchestration_card_kiro.py:74: in test_a_launchable_card_naming_no_kiro_defaults_fails_validation_saying_so
    assert [line for line in found if 'agents/fixer/agent.yaml' in line and 'names no Kiro main and backup' in line], found
E   AssertionError: []
E   assert []
FAILED <scratch>/voc-datalake/lambda/engineering/orchestration/test/test_orchestration_card_kiro.py::test_a_launchable_card_naming_no_kiro_defaults_fails_validation_saying_so
============================== 1 failed in 1.56s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/orchestration/test/test_orchestration_card_kiro.py::test_a_launchable_card_naming_no_kiro_defaults_fails_validation_saying_so
============================== 1 passed in 1.74s ===============================
```

```
============================== 1 passed in 1.77s ===============================
```

```
============================== 1 passed in 1.60s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.615.00 (the engineering agents on Kiro: a key, its models' listing, the sessions; a workspace's own whole-source erasure)'s rules, the one the break above breaks (a card naming no Kiro defaults validated (my pre-judge's break t615d2 v2)).
- **real_path**: it drives the product's own code (validate.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
