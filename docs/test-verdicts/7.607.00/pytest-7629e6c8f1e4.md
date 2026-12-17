---
item: 7.607.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_card_effort.py::test_a_cards_effort_is_never_sent_to_a_model_the_table_does_not_know
digest: f05877b6c26b72c0eb7ef576b9bf63b73f9ddd6f6632ac7ada43ce7fbad02d50
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/3g3c
sha: 4eb4d7caf18563639092f51a545aad77e6f5cd79
tree: a3f426734f65a15a44601bb0b34ac19cccb45081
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_card_effort.py::test_a_cards_effort_is_never_sent_to_a_model_the_table_does_not_know
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 61, f2bcc5d58 (tree a3204a8a), the gate's own pinned command. The author's tree was not edited.

## Break

A model the effort table does not name gets the card's effort sent anyway. In the scratch tree:

```diff
--- a/voc-datalake/lambda/engineering/runtime/harness/effort.py
+++ b/voc-datalake/lambda/engineering/runtime/harness/effort.py
@@ -34,2 +34,2 @@
-    if model_id not in CLAUDE_EFFORT:
-        return None
+    if model_id not in CLAUDE_EFFORT:
+        return card  # voc-eval2 break
```

## Red

```
_____ test_a_cards_effort_is_never_sent_to_a_model_the_table_does_not_know _____
<scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_card_effort.py:61: in test_a_cards_effort_is_never_sent_to_a_model_the_table_does_not_know
    assert ('output_config' in model_request_fields('global.anthropic.claude-opus-5', effort='high')[
E   AssertionError: assert (True, {'addi...t': 'high'}}}) == (False, {})
E     
E     At index 0 diff: True != False
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_card_effort.py::test_a_cards_effort_is_never_sent_to_a_model_the_table_does_not_know
============================== 1 failed in 0.65s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_card_effort.py::test_a_cards_effort_is_never_sent_to_a_model_the_table_does_not_know
============================== 1 passed in 0.64s ===============================
```

```
============================== 1 passed in 0.65s ===============================
```

```
============================== 1 passed in 0.64s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 61 (the engineering model plan and the plan check)'s rules, the one the break above breaks (a model the effort table does not name gets the card's effort sent anyway).
- **real_path**: it drives the product's own code (effort.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: The test's own assert fails: output_config is present for Opus 5 and Haiku 4.5's fields are not {}.
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree a3f42673 at 4eb4d7caf18563639092f51a545aad77e6f5cd79 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
