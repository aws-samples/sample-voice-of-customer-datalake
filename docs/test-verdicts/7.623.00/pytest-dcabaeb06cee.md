---
item: 7.623.00
test: voc-datalake/lambda/processor/test/test_model_check_data_path.py::test_no_processor_step_raises_a_refusal_whatever_bedrock_answers
digest: a677114db066e79112e5bfff0252f0f99e1bdb936be7d541d7b68b7abaecb8c3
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/processor/test/test_model_check_data_path.py::test_no_processor_step_raises_a_refusal_whatever_bedrock_answers
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (b737a8ada with voc-mp-e's S2a hand-over 12 and voc-lead's 07:12 lines applied, unstaged) at b737a8ada2cba6f5487fe5806c9c6a3db1b48354 (tree febaa49f), the gate's own pinned command. The author's tree was not edited.

## Break

The processor's model calls can be refused by the model check instead of always walking to Bedrock. In the scratch tree:

```diff
--- a/voc-datalake/lambda/processor/handler.py
+++ b/voc-datalake/lambda/processor/handler.py
@@ -558,1 +558,1 @@
-        converse_fn=functools.partial(converse_detailed, never_refused=True), raise_on_throttle=raise_on_throttle,
+        converse_fn=functools.partial(converse_detailed, never_refused=False), raise_on_throttle=raise_on_throttle,
```

## Red

```
_______ test_no_processor_step_raises_a_refusal_whatever_bedrock_answers _______
<scratch>/voc-datalake/lambda/processor/test/test_model_check_data_path.py:189: in test_no_processor_step_raises_a_refusal_whatever_bedrock_answers
    assert NoModelAvailable.__name__ not in world.errors_raised  # (the record-level refusal branch is never reached)
    ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   AssertionError: assert 'NoModelAvailable' not in ['NoModelAvailable', 'NoModelAvailable', 'NoModelAvailable', 'NoModelAvailable']
E    +  where 'NoModelAvailable' = NoModelAvailable.__name__
E    +  and   ['NoModelAvailable', 'NoModelAvailable', 'NoModelAvailable', 'NoModelAvailable'] = <processor.test.test_model_check_data_path._World object at 0xf1ff2a314050>.errors_raised
FAILED <scratch>/voc-datalake/lambda/processor/test/test_model_check_data_path.py::test_no_processor_step_raises_a_refusal_whatever_bedrock_answers
============================== 1 failed in 1.99s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/processor/test/test_model_check_data_path.py::test_no_processor_step_raises_a_refusal_whatever_bedrock_answers
============================== 1 passed in 2.23s ===============================
```

```
============================== 1 passed in 2.20s ===============================
```

```
============================== 1 passed in 2.18s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.623.00 (S2a: the pickers, the model resolution and every model call read the model check)'s rules, the one the break above breaks (the processor's model calls can be refused by the model check instead of always walking to Bedrock).
- **real_path**: it drives the product's own code (handler.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree 69bf83bb at 70aceb5cd9e9613eff1765b11ce6f6ffed48688f (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
