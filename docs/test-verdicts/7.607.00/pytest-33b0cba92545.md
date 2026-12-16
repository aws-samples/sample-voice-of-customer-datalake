---
item: 7.607.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_model_fallback.py::test_a_fable_refusal_goes_on_with_opus_in_a_new_conversation_from_the_notes
digest: 1f46225a03341ea0494ce0f018d61a16e0ac3bfa2f330145fc2bb37b1b5de3f0
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/3g3c
sha: f2bcc5d58
tree: a3204a8a3c9d94e093da64173607d95932edfc45
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The engineering model plan (the owner's item of 2026-12-14; train 61, voc-lead's 13:51 and 14:11).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_model_fallback.py::test_a_fable_refusal_goes_on_with_opus_in_a_new_conversation_from_the_notes
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 61, f2bcc5d58 (tree a3204a8a), the gate's own pinned command. The author's tree was not edited.

## Break

A Fable refusal starts the new conversation on Fable again instead of switching to its fallback, Opus. In the scratch tree:

```diff
--- a/voc-datalake/lambda/engineering/runtime/harness/converse_loop.py
+++ b/voc-datalake/lambda/engineering/runtime/harness/converse_loop.py
@@ -236,1 +236,1 @@
-        declined, self._model_id = self._model_id, FALLBACK[self._model_id]
+        declined = self._model_id  # voc-eval2 break
```

## Red

```
_ test_a_fable_refusal_goes_on_with_opus_in_a_new_conversation_from_the_notes __
<scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_model_fallback.py:49: in test_a_fable_refusal_goes_on_with_opus_in_a_new_conversation_from_the_notes
    assert [request['modelId'] for request in bedrock.requests] == [FABLE, FABLE, OPUS]
E   AssertionError: assert ['global.anth...de-fable-5-2'] == ['global.anth...ude-opus-5-5']
E     
E     At index 2 diff: 'global.anthropic.claude-fable-5-2' != 'global.anthropic.claude-opus-5-5'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_model_fallback.py::test_a_fable_refusal_goes_on_with_opus_in_a_new_conversation_from_the_notes
============================== 1 failed in 0.19s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_model_fallback.py::test_a_fable_refusal_goes_on_with_opus_in_a_new_conversation_from_the_notes
============================== 1 passed in 0.15s ===============================
```

```
============================== 1 passed in 0.15s ===============================
```

```
============================== 1 passed in 0.15s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 61 (the engineering model plan and the plan check)'s rules, the one the break above breaks (a Fable refusal starts the new conversation on Fable again instead of switching to its fallback, Opus).
- **real_path**: it drives the product's own code (converse_loop.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert [request['modelId'] for request in bedrock.requests] == [FABLE, FABLE, OPUS] (gets three FABLE), in the test function.
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
