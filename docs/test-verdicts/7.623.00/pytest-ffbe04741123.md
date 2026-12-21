---
item: 7.623.00
test: voc-datalake/lambda/shared/test/test_model_fallback.py::test_a_failed_models_own_error_on_the_data_path_is_passed_over_and_said
digest: cb099431fb905266c76a73510cf5a27b0f7ec9f1119b8ae9a0244883df83e18c
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e
sha: b737a8ada2cba6f5487fe5806c9c6a3db1b48354
tree: febaa49ff8b5a842676987f24417834e5cd11cc2
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The pickers' API, the model resolution and every model call read 7.618.00's model check: the lists hold only the models the deployment can call, and the data path is never refused by the check, only…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_model_fallback.py::test_a_failed_models_own_error_on_the_data_path_is_passed_over_and_said
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (b737a8ada with voc-mp-e's S2a hand-over 12 and voc-lead's 07:12 lines applied, unstaged) at b737a8ada2cba6f5487fe5806c9c6a3db1b48354 (tree febaa49f), the gate's own pinned command. The author's tree was not edited.

## Break

A failed model's own error on the data path is passed over without a warning. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/model_fallback.py
+++ b/voc-datalake/lambda/shared/model_fallback.py
@@ -197,2 +197,1 @@
-                logger.warning("Model check: a model it fails could not serve the data path's call either",
-                               extra={'surface': surface, 'model_id': model, 'error_code': error_code(error)})
+                pass
```

## Red

```
___ test_a_failed_models_own_error_on_the_data_path_is_passed_over_and_said ____
<scratch>/voc-datalake/lambda/shared/test/test_model_fallback.py:311: in test_a_failed_models_own_error_on_the_data_path_is_passed_over_and_said
    assert (asked, model_fallback.error_code(raised.value), said) == (
E   AssertionError: assert (['global.ant...xception', []) == (['global.ant...dException'}])
E     
E     At index 2 diff: [] != [{'surface': 'enrichment', 'model_id': 'global.anthropic.claude-haiku-5-5', 'error_code': 'AccessDeniedException'}]
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_model_fallback.py::test_a_failed_models_own_error_on_the_data_path_is_passed_over_and_said
============================== 1 failed in 1.75s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_model_fallback.py::test_a_failed_models_own_error_on_the_data_path_is_passed_over_and_said
============================== 1 passed in 1.71s ===============================
```

```
============================== 1 passed in 1.69s ===============================
```

```
============================== 1 passed in 1.73s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.623.00 (S2a: the pickers, the model resolution and every model call read the model check)'s rules, the one the break above breaks (a failed model's own error on the data path is passed over without a warning).
- **real_path**: it drives the product's own code (model_fallback.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
