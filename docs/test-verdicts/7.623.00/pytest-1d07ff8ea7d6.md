---
item: 7.623.00
test: voc-datalake/lambda/processor/test/test_handler_mutation.py::TestRecordHandlerResponses::test_each_processing_error_has_its_own_fixed_words
digest: 354bb7e4bc693ab41828e8a1206827da868bfc78c5992ea57c01843b4cf2f0ec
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/processor/test/test_handler_mutation.py::TestRecordHandlerResponses::test_each_processing_error_has_its_own_fixed_words
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (b737a8ada with voc-mp-e's S2a hand-over 12 and voc-lead's 07:12 lines applied, unstaged) at b737a8ada2cba6f5487fe5806c9c6a3db1b48354 (tree febaa49f), the gate's own pinned command. The author's tree was not edited.

## Break

A record the model check refuses is reported with the generic processing-failed message instead of its own refusal words. In the scratch tree:

```diff
--- a/voc-datalake/lambda/processor/handler.py
+++ b/voc-datalake/lambda/processor/handler.py
@@ -341,1 +341,1 @@
-    return MODEL_REFUSED_MESSAGE if isinstance(error, NoModelAvailable) else PROCESSING_FAILED_MESSAGE
+    return PROCESSING_FAILED_MESSAGE
```

## Red

```
_ TestRecordHandlerResponses.test_each_processing_error_has_its_own_fixed_words _
<scratch>/voc-datalake/lambda/processor/test/test_handler_mutation.py:960: in test_each_processing_error_has_its_own_fixed_words
    assert [handler._error_message(e) for e in (
E   AssertionError: assert ['Bedrock thr...udWatch logs'] == ['Bedrock thr...udWatch logs']
E     
E     At index 1 diff: 'Processing failed; details are in the processor CloudWatch logs' != 'The model check refused a model call (Administration -> AI models); SQS will retry the message, then the processing DLQ keeps it'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/processor/test/test_handler_mutation.py::TestRecordHandlerResponses::test_each_processing_error_has_its_own_fixed_words
============================== 1 failed in 2.00s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/processor/test/test_handler_mutation.py::TestRecordHandlerResponses::test_each_processing_error_has_its_own_fixed_words
============================== 1 passed in 1.96s ===============================
```

```
============================== 1 passed in 1.95s ===============================
```

```
============================== 1 passed in 1.95s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.623.00 (S2a: the pickers, the model resolution and every model call read the model check)'s rules, the one the break above breaks (a record the model check refuses is reported with the generic processing-failed message instead of its own refusal words).
- **real_path**: it drives the product's own code (handler.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree 69bf83bb at 70aceb5cd9e9613eff1765b11ce6f6ffed48688f (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
