---
item: 7.625.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_start_model_check.py::test_a_roles_own_choice_and_a_cards_model_fall_within_their_families
digest: 265b0424f4df097f36cbf6136be87a9320dee335ba417029dfdbf1f65f33ad57
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e
sha: 956c28fc7da744168f48f4d877bf66b90526081d
tree: 8e1f81c183e76440024dc8e7201293b674185a81
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The agents read the model check too: a plan step and an engineering run start only on a model the deployment can call, falling within its family to one that passes, and are refused in the check's wor…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_start_model_check.py::test_a_roles_own_choice_and_a_cards_model_fall_within_their_families
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (956c28fc7 with 7.625.00's first parts applied, unstaged: S3's hand-over 2 and voc-mp-d's -7621-2 and -7625-4) at 956c28fc7da744168f48f4d877bf66b90526081d (tree 8e1f81c1), the gate's own pinned command. The author's tree was not edited.

## Break

With no run choice, a role whose own or card model the check fails keeps that model instead of its family's passing one. In the scratch tree:

```diff
--- a/voc-datalake/lambda/engineering/runtime/model_check_start.py
+++ b/voc-datalake/lambda/engineering/runtime/model_check_start.py
@@ -89,1 +89,1 @@
-        return Judged('', {**roles, **moved}, tuple(falls))
+        return Judged('', dict(roles), tuple(falls))
```

## Red

```
_____ test_a_roles_own_choice_and_a_cards_model_fall_within_their_families _____
<scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_start_model_check.py:68: in test_a_roles_own_choice_and_a_cards_model_fall_within_their_families
    assert (judged.choice, judged.roles, set(judged.falls)) == ('', {'hunter': OPUS5, 'fixer': SONNET5}, {
E   AssertionError: assert ('', {'hunter...ude-opus-5')}) == ('', {'hunter...ude-opus-5')})
E     
E     At index 1 diff: {'hunter': 'opus'} != {'hunter': 'global.anthropic.claude-opus-5', 'fixer': 'global.anthropic.claude-sonnet-5'}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_start_model_check.py::test_a_roles_own_choice_and_a_cards_model_fall_within_their_families
============================== 1 failed in 0.61s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_start_model_check.py::test_a_roles_own_choice_and_a_cards_model_fall_within_their_families
============================== 1 passed in 0.60s ===============================
```

```
============================== 1 passed in 0.57s ===============================
```

```
============================== 1 passed in 0.63s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.625.00 (S3: the engineering runs and the plan step read the model check)'s rules, the one the break above breaks (with no run choice, a role whose own or card model the check fails keeps that model instead of its family's passing one).
- **real_path**: it drives the product's own code (model_check_start.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
