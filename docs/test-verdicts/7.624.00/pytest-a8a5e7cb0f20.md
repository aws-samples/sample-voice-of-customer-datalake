---
item: 7.624.00
test: voc-datalake/plugins/web_reviews/ingestor/test_web_search_reader.py::TestTheHandler::test_a_failed_models_own_refusal_never_replaces_the_passing_models_throttle
digest: 2f8c7dcac0424015d702b69f27e61320595279cd35e53c0777dbe6fc7148a6ce
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e
sha: d66fc1a34e114f0db112ab4bc4d27409d4fd64fd
tree: 25887c961b6240a9060217009c6c052f3427e417
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Two importer data-loss fixes: the web reviews ingestor keeps a later page's reviews when a page fails, and no ingestor's watermark moves before the reviews it covers are sent.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/plugins/web_reviews/ingestor/test_web_search_reader.py::TestTheHandler::test_a_failed_models_own_refusal_never_replaces_the_passing_models_throttle
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (d66fc1a34 with S2b and voc-mp-d's parts 1-3 applied, unstaged; the ingestor's handler.py merged, 2d53db92) at d66fc1a34e114f0db112ab4bc4d27409d4fd64fd (tree 25887c96), the gate's own pinned command. The author's tree was not edited.

## Break

A model the check fails replaces the passing models' throttle with its own refusal as the run's error. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/model_fallback.py
+++ b/voc-datalake/lambda/shared/model_fallback.py
@@ -200,4 +200,5 @@
-                               extra={'surface': surface, 'model_id': model, 'error_code': error_code(error)})
-                if index + 1 < len(ordered):  # (the walk moved on from it: recorded, as from any model)
-                    record_fallback(surface, model, ordered[index + 1], reason(error))
-                continue
+                               extra={'surface': surface, 'model_id': model, 'error_code': error_code(error)})
+                if index + 1 < len(ordered):  # (the walk moved on from it: recorded, as from any model)
+                    record_fallback(surface, model, ordered[index + 1], reason(error))
+                first_error = error
+                continue
```

## Red

```
_ TestTheHandler.test_a_failed_models_own_refusal_never_replaces_the_passing_models_throttle _
<scratch>/voc-datalake/plugins/web_reviews/ingestor/test_web_search_reader.py:312: in test_a_failed_models_own_refusal_never_replaces_the_passing_models_throttle
    assert (asked[-1], len(asked), errors) == (
E   AssertionError: assert ('openai.gpt-... Forbidden)']) == ('openai.gpt-...y requests)'])
E     
E     At index 2 diff: ['Trustpilot: Amazon Bedrock web search failed (HTTP 403: Forbidden)'] != ['Trustpilot: Amazon Bedrock web search failed (HTTP 429: Too many requests)']
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/plugins/web_reviews/ingestor/test_web_search_reader.py::TestTheHandler::test_a_failed_models_own_refusal_never_replaces_the_passing_models_throttle
============================== 1 failed in 1.19s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/plugins/web_reviews/ingestor/test_web_search_reader.py::TestTheHandler::test_a_failed_models_own_refusal_never_replaces_the_passing_models_throttle
============================== 1 passed in 1.15s ===============================
```

```
============================== 1 passed in 1.08s ===============================
```

```
============================== 1 passed in 1.19s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.624.00 (S2b: the chat and the assistant's runs read the model check)'s rules, the one the break above breaks (a model the check fails replaces the passing models' throttle with its own refusal as the run's error).
- **real_path**: it drives the product's own code (model_fallback.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
