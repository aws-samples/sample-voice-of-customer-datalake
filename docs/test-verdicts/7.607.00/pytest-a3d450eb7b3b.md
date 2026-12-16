---
item: 7.607.00
test: voc-datalake/lambda/engineering/test/test_model_choices_effort.py::test_a_cards_effort_never_reaches_auto_on_kiro_nor_a_model_the_table_does_not_name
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/test/test_model_choices_effort.py::test_a_cards_effort_never_reaches_auto_on_kiro_nor_a_model_the_table_does_not_name
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 61, f2bcc5d58 (tree a3204a8a), the gate's own pinned command. The author's tree was not edited.

## Break

On Kiro the effort check ignores the role's choice and judges the card's model, so auto and a model the table does not name are said to take the card's effort. In the scratch tree:

```diff
--- a/voc-datalake/lambda/engineering/model_choices.py
+++ b/voc-datalake/lambda/engineering/model_choices.py
@@ -78,1 +78,1 @@
-        name = kiro_model(choice, chosen=True) if choice else kiro_model(card_model)
+        name = kiro_model(card_model)  # voc-eval2 break
```

## Red

```
_ test_a_cards_effort_never_reaches_auto_on_kiro_nor_a_model_the_table_does_not_name _
<scratch>/voc-datalake/lambda/engineering/test/test_model_choices_effort.py:22: in test_a_cards_effort_never_reaches_auto_on_kiro_nor_a_model_the_table_does_not_name
    assert [effort_applies(OPUS, choice, 'kiro') for choice in ('', 'haiku', 'auto', 'claude-opus-5')] == [
E   assert [True, True, True, True] == [True, True, False, False]
E     
E     At index 2 diff: True != False
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/engineering/test/test_model_choices_effort.py::test_a_cards_effort_never_reaches_auto_on_kiro_nor_a_model_the_table_does_not_name
============================== 1 failed in 0.27s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/test/test_model_choices_effort.py::test_a_cards_effort_never_reaches_auto_on_kiro_nor_a_model_the_table_does_not_name
============================== 1 passed in 0.26s ===============================
```

```
============================== 1 passed in 0.25s ===============================
```

```
============================== 1 passed in 0.25s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 61 (the engineering model plan and the plan check)'s rules, the one the break above breaks (on Kiro the effort check ignores the role's choice and judges the card's model, so auto and a model the table does not name are said to take the card's effort).
- **real_path**: it drives the product's own code (model_choices.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: the first assert [effort_applies(OPUS, choice, 'kiro') ...] == [True, True, False, False] (gets all True), in the test function.
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
