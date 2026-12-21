---
item: 7.623.00
test: voc-datalake/lambda/shared/test/test_categorization_mutation.py::TestEnrichmentCall::test_bedrocks_own_refusal_of_a_call_is_a_failed_call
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_categorization_mutation.py::TestEnrichmentCall::test_bedrocks_own_refusal_of_a_call_is_a_failed_call
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (b737a8ada with voc-mp-e's S2a hand-over 12 and voc-lead's 07:12 lines applied, unstaged) at b737a8ada2cba6f5487fe5806c9c6a3db1b48354 (tree febaa49f), the gate's own pinned command. The author's tree was not edited.

## Break

An unexpected Bedrock error (its own refusal of a call) is a failed call whose metadata no longer names the error it met. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/categorization.py
+++ b/voc-datalake/lambda/shared/categorization.py
@@ -429,3 +429,3 @@
-    except Exception as e:
-        logger.error(f"Unexpected Bedrock error: {e}", exc_info=True)
-        return {'insights': {}, 'metadata': {**attempt, 'error': str(e)}}
+    except Exception as e:
+        logger.error(f"Unexpected Bedrock error: {e}", exc_info=True)
+        return {'insights': {}, 'metadata': {**attempt, 'error': 'unexpected'}}
```

## Red

```
___ TestEnrichmentCall.test_bedrocks_own_refusal_of_a_call_is_a_failed_call ____
<scratch>/voc-datalake/lambda/shared/test/test_categorization_mutation.py:438: in test_bedrocks_own_refusal_of_a_call_is_a_failed_call
    assert (result['insights'], 'AccessDeniedException' in result['metadata']['error']) == ({}, True)
E   assert ({}, False) == ({}, True)
E     
E     At index 1 diff: False != True
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_categorization_mutation.py::TestEnrichmentCall::test_bedrocks_own_refusal_of_a_call_is_a_failed_call
============================== 1 failed in 1.24s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_categorization_mutation.py::TestEnrichmentCall::test_bedrocks_own_refusal_of_a_call_is_a_failed_call
============================== 1 passed in 1.20s ===============================
```

```
============================== 1 passed in 1.19s ===============================
```

```
============================== 1 passed in 1.19s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.623.00 (S2a: the pickers, the model resolution and every model call read the model check)'s rules, the one the break above breaks (an unexpected Bedrock error (its own refusal of a call) is a failed call whose metadata no longer names the error it met).
- **real_path**: it drives the product's own code (categorization.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
