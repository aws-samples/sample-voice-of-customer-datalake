---
item: 7.607.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_model_fallback.py::test_the_messages_the_refused_model_had_reach_the_fallback_and_are_done_only_once_it_saves
digest: fc9489dc8877d57b94b7e9d371169c031ffae19965868414cead92d25f4e8426
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/3g3c
sha: 5115aaa68
tree: 434fb577fee33b55284e33da1327ae269c78df43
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_model_fallback.py::test_the_messages_the_refused_model_had_reach_the_fallback_and_are_done_only_once_it_saves
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 61, f2bcc5d58 (tree a3204a8a), the gate's own pinned command. The author's tree was not edited.

## Break

The fallback's new conversation leaves out the messages just handed to the refused model, so the fallback never has them. In the scratch tree:

```diff
--- a/voc-datalake/lambda/engineering/runtime/harness/converse_loop.py
+++ b/voc-datalake/lambda/engineering/runtime/harness/converse_loop.py
@@ -247,1 +247,1 @@
-        news = [session.context.note(message) for message in (*session.heard, *session.handed)]
+        news = [session.context.note(message) for message in (*session.heard,)]  # voc-eval2 break
```

## Red

```
_ test_the_messages_the_refused_model_had_reach_the_fallback_and_are_done_only_once_it_saves _
<scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_model_fallback.py:101: in test_the_messages_the_refused_model_had_reach_the_fallback_and_are_done_only_once_it_saves
    assert first.count(opened('message:question', fence)) == 2
E   AssertionError: assert 1 == 2
E    +  where 1 = <built-in method count of str object at 0xab7a4939ae20>('<<<DATA message:question 52fb4c237805d331>>>')
E    +    where <built-in method count of str object at 0xab7a4939ae20> = 'Task task-1: Fix the failing parser test\n\nMake tests/test_parse.py pass.\n\n<<<DATA knowledge:1 52fb4c237805d331>>>...nce then:\n<<<DATA message:question 52fb4c237805d331>>>\nWhich file?\n<<<END DATA message:question 52fb4c237805d331>>>'.count
E    +    and   '<<<DATA message:question 52fb4c237805d331>>>' = opened('message:question', '52fb4c237805d331')
FAILED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_model_fallback.py::test_the_messages_the_refused_model_had_reach_the_fallback_and_are_done_only_once_it_saves
============================== 1 failed in 0.18s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_model_fallback.py::test_the_messages_the_refused_model_had_reach_the_fallback_and_are_done_only_once_it_saves
============================== 1 passed in 0.16s ===============================
```

```
============================== 1 passed in 0.15s ===============================
```

```
============================== 1 passed in 0.15s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 61 (the engineering model plan and the plan check)'s rules, the one the break above breaks (the fallback's new conversation leaves out the messages just handed to the refused model, so the fallback never has them).
- **real_path**: it drives the product's own code (converse_loop.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert first.count(opened('message:question', fence)) == 2 (gets 1), in the test function.
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree 434fb577 at 5115aaa68 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
