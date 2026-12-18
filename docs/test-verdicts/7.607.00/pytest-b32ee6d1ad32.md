---
item: 7.607.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_model_fallback.py::test_a_thinking_block_goes_back_byte_for_byte_in_every_later_request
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_model_fallback.py::test_a_thinking_block_goes_back_byte_for_byte_in_every_later_request
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 61, f2bcc5d58 (tree a3204a8a), the gate's own pinned command. The author's tree was not edited.

## Break

The model's reply is kept without its thinking blocks, so a thinking block is never sent back in the later requests. In the scratch tree:

```diff
--- a/voc-datalake/lambda/engineering/runtime/harness/converse_loop.py
+++ b/voc-datalake/lambda/engineering/runtime/harness/converse_loop.py
@@ -216,1 +216,1 @@
-            messages.append(message)
+            messages.append({**message, 'content': [block for block in message.get('content', []) if 'reasoningContent' not in block]})  # voc-eval2 break
```

## Red

```
_____ test_a_thinking_block_goes_back_byte_for_byte_in_every_later_request _____
<scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_model_fallback.py:139: in test_a_thinking_block_goes_back_byte_for_byte_in_every_later_request
    assert [reply['content'][0] for reply in replies] == [thought, thought]
E   AssertionError: assert [{'toolUse': .../parse.py'}}}] == [{'reasoningC...': 'sig-1'}}}]
E     
E     At index 0 diff: {'toolUse': {'toolUseId': 't1', 'name': 'read_file', 'input': {'path': 'src/parse.py'}}} != {'reasoningContent': {'reasoningText': {'text': 'the split is off by one', 'signature': 'sig-1'}}}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_model_fallback.py::test_a_thinking_block_goes_back_byte_for_byte_in_every_later_request
============================== 1 failed in 0.61s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_model_fallback.py::test_a_thinking_block_goes_back_byte_for_byte_in_every_later_request
============================== 1 passed in 0.58s ===============================
```

```
============================== 1 passed in 0.59s ===============================
```

```
============================== 1 passed in 0.59s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 61 (the engineering model plan and the plan check)'s rules, the one the break above breaks (the model's reply is kept without its thinking blocks, so a thinking block is never sent back in the later requests).
- **real_path**: it drives the product's own code (converse_loop.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert [reply['content'][0] for reply in replies] == [thought, thought] (gets the toolUse blocks), in the test function.
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree 94c6cc19 at 2038bc33e9628ea472cf609b529ced0d01eb6737 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
