---
item: 7.607.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_model_fallback.py::test_the_fallback_declining_too_is_a_crash
digest: 5a358a2d5cca8a25f42db684fa6166ae320473a402d0b06e70fbb7f1a31e61b5
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/3g3c
sha: e25cf614918ad899bc071cee3ad20432c762d71a
tree: c3c8540fc1306be5483958bff5eed7c0f6b85998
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_model_fallback.py::test_the_fallback_declining_too_is_a_crash
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 61, f2bcc5d58 (tree a3204a8a), the gate's own pinned command. The author's tree was not edited.

## Break

A refusal the session cannot fall back from (here the fallback declining too) is sent again as it was instead of raising ModelDeclined, so the session goes on to 'done'. In the scratch tree:

```diff
--- a/voc-datalake/lambda/engineering/runtime/harness/converse_loop.py
+++ b/voc-datalake/lambda/engineering/runtime/harness/converse_loop.py
@@ -260,1 +260,1 @@
-                raise ModelDeclined(f'{self._model_id} declined the request (stop reason {declined})') from None
+                return self._reply(session, messages, tools, turn)  # voc-eval2 break
```

## Red

```
__________________ test_the_fallback_declining_too_is_a_crash __________________
<scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_model_fallback.py:144: in test_the_fallback_declining_too_is_a_crash
    with pytest.raises(ModelDeclined, match=f'{OPUS} declined the request'):
         ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   Failed: DID NOT RAISE ModelDeclined
FAILED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_model_fallback.py::test_the_fallback_declining_too_is_a_crash
============================== 1 failed in 0.63s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_model_fallback.py::test_the_fallback_declining_too_is_a_crash
============================== 1 passed in 0.61s ===============================
```

```
============================== 1 passed in 0.63s ===============================
```

```
============================== 1 passed in 0.63s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 61 (the engineering model plan and the plan check)'s rules, the one the break above breaks (a refusal the session cannot fall back from (here the fallback declining too) is sent again as it was instead of raising ModelDeclined, so the session goes on to 'done').
- **real_path**: it drives the product's own code (converse_loop.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: pytest.raises(ModelDeclined, match=f'{OPUS} declined the request'): DID NOT RAISE, in the test function.
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree c3c8540f at e25cf614918ad899bc071cee3ad20432c762d71a (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
