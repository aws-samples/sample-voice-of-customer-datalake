---
item: 7.623.00
test: voc-datalake/lambda/processor/test/test_model_check_data_path.py::test_an_edited_issues_re_enrichment_is_asked_of_bedrock_and_keeps_its_new_text
digest: a677114db066e79112e5bfff0252f0f99e1bdb936be7d541d7b68b7abaecb8c3
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e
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

The pickers' API, the model resolution and every model call read 7.618.00's model check: the lists hold only the models the deployment can call, and the data path is never refused by the check, only…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/processor/test/test_model_check_data_path.py::test_an_edited_issues_re_enrichment_is_asked_of_bedrock_and_keeps_its_new_text
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (b737a8ada with voc-mp-e's S2a hand-over 12 and voc-lead's 07:12 lines applied, unstaged) at b737a8ada2cba6f5487fe5806c9c6a3db1b48354 (tree febaa49f), the gate's own pinned command. The author's tree was not edited.

## Break

An edited issue's re-enrichment runs bare enrichment steps without the processor's data-path model walk or its categories instruction. In the scratch tree:

```diff
--- a/voc-datalake/lambda/processor/handler.py
+++ b/voc-datalake/lambda/processor/handler.py
@@ -637,5 +637,6 @@
-    """The processor's enrichment of an updated copy, and the categories config (``scope``'s) it ran with."""
-    categories_config = get_categories_config(scope)
-    enrichment = run_enrichment(
-        raw_record,
-        _enrichment_steps(scope),
+    """The processor's enrichment of an updated copy, and the categories config (``scope``'s) it ran with."""
+    categories_config = get_categories_config(scope)
+    enrichment = run_enrichment(
+        raw_record,
+        EnrichmentSteps(detect_language, translate_text, get_comprehend_sentiment,
+                        functools.partial(invoke_enrichment_llm, categories_instruction='')),
```

## Red

```
_ test_an_edited_issues_re_enrichment_is_asked_of_bedrock_and_keeps_its_new_text _
<scratch>/voc-datalake/lambda/processor/test/test_model_check_data_path.py:199: in test_an_edited_issues_re_enrichment_is_asked_of_bedrock_and_keeps_its_new_text
    assert (outcome, world.asked[:1]) == ((False, 'billing'), _capacity_walk()[:1])
E   AssertionError: assert (('refused', None), []) == ((False, 'bil...e-haiku-5-5'])
E     
E     At index 0 diff: ('refused', None) != (False, 'billing')
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/processor/test/test_model_check_data_path.py::test_an_edited_issues_re_enrichment_is_asked_of_bedrock_and_keeps_its_new_text
============================== 1 failed in 1.94s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/processor/test/test_model_check_data_path.py::test_an_edited_issues_re_enrichment_is_asked_of_bedrock_and_keeps_its_new_text
============================== 1 passed in 1.94s ===============================
```

```
============================== 1 passed in 1.92s ===============================
```

```
============================== 1 passed in 1.93s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.623.00 (S2a: the pickers, the model resolution and every model call read the model check)'s rules, the one the break above breaks (an edited issue's re-enrichment runs bare enrichment steps without the processor's data-path model walk or its categories instruction).
- **real_path**: it drives the product's own code (handler.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree 69bf83bb at 70aceb5cd9e9613eff1765b11ce6f6ffed48688f (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
