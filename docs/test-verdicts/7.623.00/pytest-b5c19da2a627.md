---
item: 7.623.00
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

The pickers' API, the model resolution and every model call read 7.618.00's model check: the lists hold only the models the deployment can call, and the data path is never refused by the check, only…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/plugins/web_reviews/ingestor/test_web_search_reader.py::TestTheHandler::test_a_read_the_check_moved_counts_one_fall_by_its_surface
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (b737a8ada with voc-mp-e's S2a hand-over 12 and voc-lead's 07:12 lines applied, unstaged) at b737a8ada2cba6f5487fe5806c9c6a3db1b48354 (tree febaa49f), the gate's own pinned command. The author's tree was not edited.

## Break

A web search read walks the default surface instead of the web search surface, so its fall is counted under the wrong surface. In the scratch tree:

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
============================== 1 failed in 1.12s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/plugins/web_reviews/ingestor/test_web_search_reader.py::TestTheHandler::test_a_read_the_check_moved_counts_one_fall_by_its_surface
============================== 1 passed in 1.08s ===============================
```

```
============================== 1 passed in 1.09s ===============================
```

```
============================== 1 passed in 1.10s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.623.00 (S2a: the pickers, the model resolution and every model call read the model check)'s rules, the one the break above breaks (a web search read walks the default surface instead of the web search surface, so its fall is counted under the wrong surface).
- **real_path**: it drives the product's own code (handler.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Refitted** by voc-eval2/1 at d66fc1a34: the Break above is the earlier one's rule on the code as 7.624.00 (voc-mp-d's merge) left it (the same rule (the read's fall is counted by the web search surface), on the reader's call into the shared walk, where the merge moved the surface); the earlier diff no longer placed.
- **Judged again** by voc-eval2/1 on tree 25887c96 at d66fc1a34e114f0db112ab4bc4d27409d4fd64fd (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
