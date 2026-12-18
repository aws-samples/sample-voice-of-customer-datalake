---
item: 7.607.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_model_fallback.py::test_a_refusal_with_no_fallback_is_a_crash_after_a_checkpoint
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_model_fallback.py::test_a_refusal_with_no_fallback_is_a_crash_after_a_checkpoint
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 61, f2bcc5d58 (tree a3204a8a), the gate's own pinned command. The author's tree was not edited.

## Break

A refusal from a model with no fallback (Opus) is taken as an ordinary text reply, so the session is nudged on and ends 'done' instead of crashing. In the scratch tree:

```diff
--- a/voc-datalake/lambda/engineering/runtime/harness/converse_loop.py
+++ b/voc-datalake/lambda/engineering/runtime/harness/converse_loop.py
@@ -294,1 +294,1 @@
-        if stop in REFUSALS:
+        if stop in REFUSALS and self._model_id in FALLBACK:  # voc-eval2 break
```

## Red

```
________ test_a_refusal_with_no_fallback_is_a_crash_after_a_checkpoint _________
<scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_model_fallback.py:111: in test_a_refusal_with_no_fallback_is_a_crash_after_a_checkpoint
    with pytest.raises(ModelDeclined, match=f'{OPUS} declined the request'):
         ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   Failed: DID NOT RAISE ModelDeclined
FAILED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_model_fallback.py::test_a_refusal_with_no_fallback_is_a_crash_after_a_checkpoint
============================== 1 failed in 0.63s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_model_fallback.py::test_a_refusal_with_no_fallback_is_a_crash_after_a_checkpoint
============================== 1 passed in 0.62s ===============================
```

```
============================== 1 passed in 0.60s ===============================
```

```
============================== 1 passed in 0.59s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 61 (the engineering model plan and the plan check)'s rules, the one the break above breaks (a refusal from a model with no fallback (Opus) is taken as an ordinary text reply, so the session is nudged on and ends 'done' instead of crashing).
- **real_path**: it drives the product's own code (converse_loop.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: pytest.raises(ModelDeclined, match=f'{OPUS} declined the request'): DID NOT RAISE, in the test function.
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree 94c6cc19 at 2038bc33e9628ea472cf609b529ced0d01eb6737 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
