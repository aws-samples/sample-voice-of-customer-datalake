---
item: 7.617.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py::test_a_roles_own_choice_still_wins_over_the_judgement_setting_in_readiness
digest: 3379986323bd28f728fad595b70e41ba4e5a91d2580c00748cb047c6174edb5d
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g
sha: 70aceb5cd9e9613eff1765b11ce6f6ffed48688f
tree: 69bf83bb54e30fe296468f5ef8c8620fbc6330ae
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py::test_a_roles_own_choice_still_wins_over_the_judgement_setting_in_readiness
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (243444ff4 with the readiness fix v2 applied, unstaged) at 243444ff4c3751aeb0bdd501a5eb4e780fb693d0 (tree bdd6e0f8), the gate's own pinned command. The author's tree was not edited.

## Break

The judgement setting is placed above the roles' own choices. In the scratch tree:

```diff
--- a/voc-datalake/lambda/engineering/readiness.py
+++ b/voc-datalake/lambda/engineering/readiness.py
@@ -243,1 +243,1 @@
-        return {role: bedrock_model(self.model_choices.get(role) or self.judgement_choices.get(role, ''), card)
+        return {role: bedrock_model(self.judgement_choices.get(role) or self.model_choices.get(role, ''), card)
```

## Red

```
__ test_a_roles_own_choice_still_wins_over_the_judgement_setting_in_readiness __
<scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py:514: in test_a_roles_own_choice_still_wins_over_the_judgement_setting_in_readiness
    assert (check.status, FABLE in check.detail) == ('pass', False)
E   AssertionError: assert ('fail', True) == ('pass', False)
E     
E     At index 0 diff: 'fail' != 'pass'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py::test_a_roles_own_choice_still_wins_over_the_judgement_setting_in_readiness
============================== 1 failed in 1.06s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py::test_a_roles_own_choice_still_wins_over_the_judgement_setting_in_readiness
============================== 1 passed in 1.03s ===============================
```

```
============================== 1 passed in 1.02s ===============================
```

```
============================== 1 passed in 1.05s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.617.00 (readiness and the judgement seats' Fable setting)'s rules, the one the break above breaks (the judgement setting is placed above the roles' own choices).
- **real_path**: it drives the product's own code (readiness.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree 69bf83bb at 70aceb5cd9e9613eff1765b11ce6f6ffed48688f (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
