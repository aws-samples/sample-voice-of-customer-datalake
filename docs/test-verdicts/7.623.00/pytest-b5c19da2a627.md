---
item: 7.623.00
test: voc-datalake/plugins/web_reviews/ingestor/test_web_search_reader.py::TestTheHandler::test_a_read_the_check_moved_counts_one_fall_by_its_surface
digest: 2238690d0690b233dab5ba28d1d2743de599e50ce23fb44762b79e7c1ed6e3bf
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/plugins/web_reviews/ingestor/test_web_search_reader.py::TestTheHandler::test_a_read_the_check_moved_counts_one_fall_by_its_surface
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (b737a8ada with voc-mp-e's S2a hand-over 12 and voc-lead's 07:12 lines applied, unstaged) at b737a8ada2cba6f5487fe5806c9c6a3db1b48354 (tree febaa49f), the gate's own pinned command. The author's tree was not edited.

## Break

A web search read walks the default surface instead of the web search surface, so its fall is counted under the wrong surface. In the scratch tree:

```diff
--- a/voc-datalake/plugins/web_reviews/ingestor/handler.py
+++ b/voc-datalake/plugins/web_reviews/ingestor/handler.py
@@ -436,1 +436,1 @@
-        chain, passing = data_path_chain(resolved_model_id(WEB_SEARCH_SURFACE), WEB_SEARCH_SURFACE)
+        chain, passing = data_path_chain(resolved_model_id(WEB_SEARCH_SURFACE))
```

## Red

```
__ TestTheHandler.test_a_read_the_check_moved_counts_one_fall_by_its_surface ___
<scratch>/voc-datalake/plugins/web_reviews/ingestor/test_web_search_reader.py:274: in test_a_read_the_check_moved_counts_one_fall_by_its_surface
    assert reader.call_args.args[1][0] == 'openai.gpt-5.6-terra'
E   AssertionError: assert 'global.anthr...de-sonnet-5-5' == 'openai.gpt-5.6-terra'
E     
E     - openai.gpt-5.6-terra
E     + global.anthropic.claude-sonnet-5-5
FAILED <scratch>/voc-datalake/plugins/web_reviews/ingestor/test_web_search_reader.py::TestTheHandler::test_a_read_the_check_moved_counts_one_fall_by_its_surface
============================== 1 failed in 1.06s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/plugins/web_reviews/ingestor/test_web_search_reader.py::TestTheHandler::test_a_read_the_check_moved_counts_one_fall_by_its_surface
============================== 1 passed in 1.03s ===============================
```

```
============================== 1 passed in 1.02s ===============================
```

```
============================== 1 passed in 1.02s ===============================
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
