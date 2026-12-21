---
item: 7.623.00
test: voc-datalake/lambda/email_intake/test/test_model_calls_and_handler.py::test_a_refused_gate_counts_one_refusal_for_the_call_it_skips_and_no_fall
digest: c09576428241a8b3f6c2221c766a50572f9a5f39ecbb003ae39b99db438232b4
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/email_intake/test/test_model_calls_and_handler.py::test_a_refused_gate_counts_one_refusal_for_the_call_it_skips_and_no_fall
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (b737a8ada with voc-mp-e's S2a hand-over 12 and voc-lead's 07:12 lines applied, unstaged) at b737a8ada2cba6f5487fe5806c9c6a3db1b48354 (tree febaa49f), the gate's own pinned command. The author's tree was not edited.

## Break

A relevance gate the model check refuses is skipped without counting a refusal. In the scratch tree:

```diff
--- a/voc-datalake/lambda/email_intake/model_calls.py
+++ b/voc-datalake/lambda/email_intake/model_calls.py
@@ -86,1 +86,1 @@
-        count_model_check(MODEL_REFUSED_METRIC, SURFACE)
+        pass
```

## Red

```
___ test_a_refused_gate_counts_one_refusal_for_the_call_it_skips_and_no_fall ___
<scratch>/voc-datalake/lambda/email_intake/test/test_model_calls_and_handler.py:208: in test_a_refused_gate_counts_one_refusal_for_the_call_it_skips_and_no_fall
    assert [(line['_aws']['CloudWatchMetrics'][0]['Metrics'][0]['Name'], line['Surface']) for line in lines] == [
E   AssertionError: assert [] == [('ModelRefused', 'utility')]
E     
E     Right contains one more item: ('ModelRefused', 'utility')
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/email_intake/test/test_model_calls_and_handler.py::test_a_refused_gate_counts_one_refusal_for_the_call_it_skips_and_no_fall
============================== 1 failed in 0.48s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/email_intake/test/test_model_calls_and_handler.py::test_a_refused_gate_counts_one_refusal_for_the_call_it_skips_and_no_fall
============================== 1 passed in 0.43s ===============================
```

```
============================== 1 passed in 0.54s ===============================
```

```
============================== 1 passed in 0.43s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.623.00 (S2a: the pickers, the model resolution and every model call read the model check)'s rules, the one the break above breaks (a relevance gate the model check refuses is skipped without counting a refusal).
- **real_path**: it drives the product's own code (model_calls.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
