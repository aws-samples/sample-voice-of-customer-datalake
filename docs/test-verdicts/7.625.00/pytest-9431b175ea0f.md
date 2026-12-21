---
item: 7.625.00
test: voc-datalake/lambda/processor/test/test_large_message.py::test_a_failed_translation_of_it_with_no_other_large_field_is_stored_whole_just_under_the_limit
digest: 169987ca0192d930a50d0b74c6be3c667f3b5b63157bd99ca23de3fb388f6d0e
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d
sha: 956c28fc7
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/processor/test/test_large_message.py::test_a_failed_translation_of_it_with_no_other_large_field_is_stored_whole_just_under_the_limit
```



## Break

The item's normalized text (the translation, or the original text when the translation falls back) is stored cut to the translation service's length, not whole.

```diff
diff --git a/voc-datalake/lambda/shared/categorization.py b/voc-datalake/lambda/shared/categorization.py
--- a/voc-datalake/lambda/shared/categorization.py
+++ b/voc-datalake/lambda/shared/categorization.py
@@ -596,7 +596,7 @@
 
     attributes = {
         'original_language': original_language,
-        'normalized_text': normalized_text if original_language != primary_language else None,
+        'normalized_text': normalized_text[:MAX_SERVICE_TEXT_CHARS] if original_language != primary_language else None,
         'category': preset_category or category,
         'subcategory': preset_subcategory or subcategory,
         'journey_stage': insights.get('journey_stage', 'unknown'),
```

## Red

```
collected 1 item
voc-datalake/lambda/processor/test/test_large_message.py F               [100%]
voc-datalake/lambda/processor/test/test_large_message.py:56: in test_a_failed_translation_of_it_with_no_other_large_field_is_stored_whole_just_under_the_limit
E   AssertionError: assert ('success', False) == ('success', True)
E     
E     At index 1 diff: False != True
E     Use -v to get more diff
FAILED voc-datalake/lambda/processor/test/test_large_message.py::test_a_failed_translation_of_it_with_no_other_large_field_is_stored_whole_just_under_the_limit
========================= 1 failed, 1 warning in 0.75s =========================
```

## Green

After `categorization.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/processor/test/test_large_message.py .               [100%]
========================= 1 passed, 1 warning in 0.72s =========================
```

```
collected 1 item
voc-datalake/lambda/processor/test/test_large_message.py .               [100%]
========================= 1 passed, 1 warning in 0.67s =========================
```

```
collected 1 item
voc-datalake/lambda/processor/test/test_large_message.py .               [100%]
========================= 1 passed, 1 warning in 0.68s =========================
```

## Reasons

- **Tests the item.** A failed translation of it with no other large field is stored whole just under the limit.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (the item's normalized text (the translation, or the original text when the translation falls back) is stored cut to the translation service's length, not whole), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.625.00's (voc-mp-d's gaps part A, the large message; voc-lead 12-21 15:02) at 956c28fc7 with 7.625.00's working tree. The test's world fakes the translation as the identity (test_source_updates.world), so the fallback it names is that fake's answer; the break is in the attribute the enrichment stores from it.
