---
item: 7.607.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_kiro_harness.py::test_a_cards_effort_never_reaches_a_kiro_model_the_table_does_not_name
digest: 4f118486bf01675cbd0373b510b1a15cebf814942c1b3f3d008a6ce69a6cb877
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_kiro_harness.py::test_a_cards_effort_never_reaches_a_kiro_model_the_table_does_not_name
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 61, f2bcc5d58 (tree a3204a8a), the gate's own pinned command. The author's tree was not edited.

## Break

A Kiro session sets the card's effort even for a chosen Kiro model the table does not name. In the scratch tree:

```diff
--- a/voc-datalake/lambda/engineering/runtime/harness/kiro.py
+++ b/voc-datalake/lambda/engineering/runtime/harness/kiro.py
@@ -780,1 +780,1 @@
-        wanted = (self.adapter.effort if model in KIRO_EFFORT else '') or KIRO_EFFORT.get(model, '')
+        wanted = self.adapter.effort or KIRO_EFFORT.get(model, '')  # voc-eval2 break
```

## Red

```
____ test_a_cards_effort_never_reaches_a_kiro_model_the_table_does_not_name ____
<scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_kiro_harness.py:482: in test_a_cards_effort_never_reaches_a_kiro_model_the_table_does_not_name
    assert ([e['configured'] for e in _log(log) if 'configured' in e],
E   AssertionError: assert (['mode', 'mo...rtLevel'], []) == (['mode', 'model'], [])
E     
E     At index 0 diff: ['mode', 'model', 'effortLevel'] != ['mode', 'model']
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_kiro_harness.py::test_a_cards_effort_never_reaches_a_kiro_model_the_table_does_not_name
============================== 1 failed in 0.74s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_kiro_harness.py::test_a_cards_effort_never_reaches_a_kiro_model_the_table_does_not_name
============================== 1 passed in 0.74s ===============================
```

```
============================== 1 passed in 0.72s ===============================
```

```
============================== 1 passed in 0.77s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 61 (the engineering model plan and the plan check)'s rules, the one the break above breaks (a Kiro session sets the card's effort even for a chosen Kiro model the table does not name).
- **real_path**: it drives the product's own code (kiro.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: The test's second assert fails: the configured list includes 'effortLevel' (and a kiro_settings event if the fake does not take it).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree a3f42673 at 4eb4d7caf18563639092f51a545aad77e6f5cd79 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
