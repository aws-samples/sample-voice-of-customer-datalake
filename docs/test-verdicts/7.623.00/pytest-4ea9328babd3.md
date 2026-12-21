---
item: 7.623.00
test: voc-datalake/lambda/shared/test/test_categorization_mutation.py::TestEnrichmentCall::test_enrichment_reads_no_model_settings_of_its_own
digest: ee663c3a76d54fe1bf92776e43566affae17fe0422105c03352542ae302bf71a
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_categorization_mutation.py::TestEnrichmentCall::test_enrichment_reads_no_model_settings_of_its_own
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (b737a8ada with voc-mp-e's S2a hand-over 12 and voc-lead's 07:12 lines applied, unstaged) at b737a8ada2cba6f5487fe5806c9c6a3db1b48354 (tree febaa49f), the gate's own pinned command. The author's tree was not edited.

## Break

Enrichment reads the model settings again on its own to name the requested model instead of using the model it was given. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/categorization.py
+++ b/voc-datalake/lambda/shared/categorization.py
@@ -415,1 +415,2 @@
-        attempt['requested_model'] = _requested_model(answer, active_model)
+        attempt['requested_model'] = _requested_model(answer, __import__(
+            'shared.model_config', fromlist=['resolved_model_id']).resolved_model_id(ENRICHMENT_SURFACE))
```

## Red

```
____ TestEnrichmentCall.test_enrichment_reads_no_model_settings_of_its_own _____
<scratch>/voc-datalake/lambda/shared/test/test_categorization_mutation.py:346: in test_enrichment_reads_no_model_settings_of_its_own
    assert settings_read.call_count == 0  # (the model is resolved once, get_active_model_id; converse names the rest)
    ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   AssertionError: assert 3 == 0
E    +  where 3 = <MagicMock name='get_dynamodb_resource' id='256153558878928'>.call_count
FAILED <scratch>/voc-datalake/lambda/shared/test/test_categorization_mutation.py::TestEnrichmentCall::test_enrichment_reads_no_model_settings_of_its_own
============================== 1 failed in 1.26s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_categorization_mutation.py::TestEnrichmentCall::test_enrichment_reads_no_model_settings_of_its_own
============================== 1 passed in 1.24s ===============================
```

```
============================== 1 passed in 1.20s ===============================
```

```
============================== 1 passed in 1.38s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.623.00 (S2a: the pickers, the model resolution and every model call read the model check)'s rules, the one the break above breaks (enrichment reads the model settings again on its own to name the requested model instead of using the model it was given).
- **real_path**: it drives the product's own code (categorization.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
