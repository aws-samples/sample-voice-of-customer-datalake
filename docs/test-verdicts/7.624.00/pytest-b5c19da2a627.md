---
item: 7.624.00
test: voc-datalake/plugins/web_reviews/ingestor/test_web_search_reader.py::TestTheHandler::test_a_read_the_check_moved_counts_one_fall_by_its_surface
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/plugins/web_reviews/ingestor/test_web_search_reader.py::TestTheHandler::test_a_read_the_check_moved_counts_one_fall_by_its_surface
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (d66fc1a34 with S2b and voc-mp-d's parts 1-3 applied, unstaged; the ingestor's handler.py merged, 2d53db92) at d66fc1a34e114f0db112ab4bc4d27409d4fd64fd (tree 25887c96), the gate's own pinned command. The author's tree was not edited.

## Break

The web reviews read walks the default surface's models, not the web search surface's, so the check's fall is not counted by its surface. In the scratch tree:

```diff
--- a/voc-datalake/plugins/web_reviews/ingestor/web_search_reader.py
+++ b/voc-datalake/plugins/web_reviews/ingestor/web_search_reader.py
@@ -281,2 +281,2 @@
-    _model, read = run_on_data_path(
-        WEB_SEARCH_SURFACE,
+    _model, read = run_on_data_path(
+        'enrichment',
```

## Red

```
__ TestTheHandler.test_a_read_the_check_moved_counts_one_fall_by_its_surface ___
<scratch>/voc-datalake/plugins/web_reviews/ingestor/test_web_search_reader.py:292: in test_a_read_the_check_moved_counts_one_fall_by_its_surface
    assert (asked, counts) == (['openai.gpt-5.6-terra'], ['ModelCheckFall'])
E   AssertionError: assert (['global.ant...elCheckFall']) == (['openai.gpt...elCheckFall'])
E     
E     At index 0 diff: ['global.anthropic.claude-haiku-5-5'] != ['openai.gpt-5.6-terra']
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/plugins/web_reviews/ingestor/test_web_search_reader.py::TestTheHandler::test_a_read_the_check_moved_counts_one_fall_by_its_surface
============================== 1 failed in 1.19s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/plugins/web_reviews/ingestor/test_web_search_reader.py::TestTheHandler::test_a_read_the_check_moved_counts_one_fall_by_its_surface
============================== 1 passed in 1.16s ===============================
```

```
============================== 1 passed in 1.16s ===============================
```

```
============================== 1 passed in 1.16s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.624.00 (S2b: the chat and the assistant's runs read the model check)'s rules, the one the break above breaks (the web reviews read walks the default surface's models, not the web search surface's, so the check's fall is not counted by its surface).
- **real_path**: it drives the product's own code (web_search_reader.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
