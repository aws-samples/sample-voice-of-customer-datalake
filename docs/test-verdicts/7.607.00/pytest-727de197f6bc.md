---
item: 7.607.00
test: voc-datalake/lambda/engineering/test/test_model_choices_effort.py::test_on_kiro_the_registry_says_a_cards_effort_for_its_model_and_never_for_auto
digest: c698dd11ef9f1e6fc065bed35b434999685b807c7b1686314687ca5c144ba5d7
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/3g3c
sha: f2bcc5d58
tree: a3204a8a3c9d94e093da64173607d95932edfc45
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/test/test_model_choices_effort.py::test_on_kiro_the_registry_says_a_cards_effort_for_its_model_and_never_for_auto
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 61, f2bcc5d58 (tree a3204a8a), the gate's own pinned command. The author's tree was not edited.

## Break

The Registry judges every card's effort as on the native harness, so a Kiro role choosing auto is said to run at the card's effort. In the scratch tree:

```diff
--- a/voc-datalake/lambda/engineering/model_choices.py
+++ b/voc-datalake/lambda/engineering/model_choices.py
@@ -103,1 +103,1 @@
-    harness: Harness = 'kiro' if card.get('runs_on') == 'kiro' else 'native'
+    harness: Harness = 'native'  # voc-eval2 break
```

## Red

```
_ test_on_kiro_the_registry_says_a_cards_effort_for_its_model_and_never_for_auto _
<scratch>/voc-datalake/lambda/engineering/test/test_model_choices_effort.py:37: in test_on_kiro_the_registry_says_a_cards_effort_for_its_model_and_never_for_auto
    assert [card_effort({**card, 'model_choice': choice}) for choice in (None, 'auto')] == ['high', None]
E   AssertionError: assert ['high', 'high'] == ['high', None]
E     
E     At index 1 diff: 'high' != None
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/engineering/test/test_model_choices_effort.py::test_on_kiro_the_registry_says_a_cards_effort_for_its_model_and_never_for_auto
============================== 1 failed in 0.28s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/test/test_model_choices_effort.py::test_on_kiro_the_registry_says_a_cards_effort_for_its_model_and_never_for_auto
============================== 1 passed in 0.26s ===============================
```

```
============================== 1 passed in 0.25s ===============================
```

```
============================== 1 passed in 0.26s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 61 (the engineering model plan and the plan check)'s rules, the one the break above breaks (the Registry judges every card's effort as on the native harness, so a Kiro role choosing auto is said to run at the card's effort).
- **real_path**: it drives the product's own code (model_choices.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert [card_effort(...) for choice in (None, 'auto')] == ['high', None] (gets ['high', 'high']), in the test function.
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
