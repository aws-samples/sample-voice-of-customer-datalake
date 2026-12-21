---
item: 7.623.00
test: voc-datalake/lambda/shared/test/test_converse_blocks.py::TestTheRequest::test_a_data_path_request_walks_past_a_model_gone_at_bedrock
digest: 8f45ec257a1ff8c08e42d9039824c21f4697f871aae0cf235977218514e976a6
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_converse_blocks.py::TestTheRequest::test_a_data_path_request_walks_past_a_model_gone_at_bedrock
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (b737a8ada with voc-mp-e's S2a hand-over 12 and voc-lead's 07:12 lines applied, unstaged) at b737a8ada2cba6f5487fe5806c9c6a3db1b48354 (tree febaa49f), the gate's own pinned command. The author's tree was not edited.

## Break

A data-path request with content blocks goes to one model only and no longer walks past a model gone at Bedrock. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/converse.py
+++ b/voc-datalake/lambda/shared/converse.py
@@ -485,2 +485,2 @@
-    if never_refused:
-        return run_on_data_path(surface, send, primary=model_id)[1]
+    if never_refused:
+        return send(model_id or resolved_model_id(surface))
```

## Red

```
__ TestTheRequest.test_a_data_path_request_walks_past_a_model_gone_at_bedrock __
<scratch>/voc-datalake/lambda/shared/test/test_converse_blocks.py:58: in test_a_data_path_request_walks_past_a_model_gone_at_bedrock
    assert [call.kwargs['modelId'] for call in client.converse.call_args_list] == [MODEL, NO_TEMPERATURE_MODEL]
E   AssertionError: assert ['global.anth...c.test-model'] == ['global.anth...de-fable-5-2']
E     
E     Right contains one more item: 'global.anthropic.claude-fable-5-2'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_converse_blocks.py::TestTheRequest::test_a_data_path_request_walks_past_a_model_gone_at_bedrock
============================== 1 failed in 1.29s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_converse_blocks.py::TestTheRequest::test_a_data_path_request_walks_past_a_model_gone_at_bedrock
============================== 1 passed in 1.20s ===============================
```

```
============================== 1 passed in 1.23s ===============================
```

```
============================== 1 passed in 1.19s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.623.00 (S2a: the pickers, the model resolution and every model call read the model check)'s rules, the one the break above breaks (a data-path request with content blocks goes to one model only and no longer walks past a model gone at Bedrock).
- **real_path**: it drives the product's own code (converse.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
