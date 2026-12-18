---
item: 7.607.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_model_fallback.py::test_a_fable_refusal_goes_on_with_opus_in_a_new_conversation_from_the_notes
digest: 20cb6ad875ba489df640f53269935853128cddbaaab83c3716e908b883ff8966
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/3g3c
sha: 2038bc33e9628ea472cf609b529ced0d01eb6737
tree: 94c6cc19314370b60df82b6a76c1bcea497c79db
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
@@ -266,1 +266,1 @@
-        declined, self._model_id = self._model_id, FALLBACK[self._model_id]
+        declined = self._model_id  # voc-eval2 break
```

## Red

```
_ test_a_fable_refusal_goes_on_with_opus_in_a_new_conversation_from_the_notes __
<scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_model_fallback.py:64: in test_a_fable_refusal_goes_on_with_opus_in_a_new_conversation_from_the_notes
    assert _models(bedrock) == [FABLE, FABLE, OPUS]
E   AssertionError: assert ['global.anth...de-fable-5-2'] == ['global.anth...ude-opus-5-5']
E     
E     At index 2 diff: 'global.anthropic.claude-fable-5-2' != 'global.anthropic.claude-opus-5-5'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_model_fallback.py::test_a_fable_refusal_goes_on_with_opus_in_a_new_conversation_from_the_notes
============================== 1 failed in 0.64s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_model_fallback.py::test_a_fable_refusal_goes_on_with_opus_in_a_new_conversation_from_the_notes
============================== 1 passed in 0.65s ===============================
```

```
============================== 1 passed in 0.62s ===============================
```

```
============================== 1 passed in 0.63s ===============================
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
- **Judged again** by voc-eval2/1 on tree 94c6cc19 at 2038bc33e9628ea472cf609b529ced0d01eb6737 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
