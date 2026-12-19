---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_participant_tokens_workspace.py::test_a_token_is_read_strongly_consistent
digest: 45391725b850049f54f5c45b1b007f8f8219e1b75f3ba51c1b9e61099a24820d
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

M3's code (train 62, the owner's yes of 12-14 20:25; voc-lead's 20:26): the pieces run --apply --hold and resume --apply need before their refusal is lifted.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_participant_tokens_workspace.py::test_a_token_is_read_strongly_consistent
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

resolve_token reads the token row eventually consistent again. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/participants_asks.py
+++ b/voc-datalake/lambda/shared/participants_asks.py
@@ -395,1 +395,1 @@
-    item = table.get_item(Key=token_key(token, kind), ConsistentRead=True).get('Item')
+    item = table.get_item(Key=token_key(token, kind), ConsistentRead=False).get('Item') # voc-eval2 break
```

## Red

```
___________________ test_a_token_is_read_strongly_consistent ___________________
<scratch>/voc-datalake/lambda/shared/test/test_participant_tokens_workspace.py:211: in test_a_token_is_read_strongly_consistent
    assert table.get_item.call_args.kwargs.get('ConsistentRead') is True
E   AssertionError: assert False is True
E    +  where False = <built-in method get of dict object at 0xfaecbd916640>('ConsistentRead')
E    +    where <built-in method get of dict object at 0xfaecbd916640> = {'Key': {'pk': 'TOKEN#b14ab63da1ac5b777c278adc989ba9941c3a97ed753f02ce7f946dd3fd1f2778', 'sk': 'UNSUB'}, 'ConsistentRead': False}.get
E    +      where {'Key': {'pk': 'TOKEN#b14ab63da1ac5b777c278adc989ba9941c3a97ed753f02ce7f946dd3fd1f2778', 'sk': 'UNSUB'}, 'ConsistentRead': False} = call(Key={'pk': 'TOKEN#b14ab63da1ac5b777c278adc989ba9941c3a97ed753f02ce7f946dd3fd1f2778', 'sk': 'UNSUB'}, ConsistentRead=False).kwargs
E    +        where call(Key={'pk': 'TOKEN#b14ab63da1ac5b777c278adc989ba9941c3a97ed753f02ce7f946dd3fd1f2778', 'sk': 'UNSUB'}, ConsistentRead=False) = <MagicMock name='mock.get_item' id='275894699960912'>.call_args
E    +          where <MagicMock name='mock.get_item' id='275894699960912'> = <MagicMock id='275894699958896'>.get_item
FAILED <scratch>/voc-datalake/lambda/shared/test/test_participant_tokens_workspace.py::test_a_token_is_read_strongly_consistent
============================== 1 failed in 1.43s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_participant_tokens_workspace.py::test_a_token_is_read_strongly_consistent
============================== 1 passed in 1.36s ===============================
```

```
============================== 1 passed in 1.39s ===============================
```

```
============================== 1 passed in 1.46s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (resolve_token reads the token row eventually consistent again.).
- **real_path**: it drives the product's own code (participants_asks.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert table.get_item.call_args.kwargs.get('ConsistentRead') is True
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree c3c8540f at e25cf614918ad899bc071cee3ad20432c762d71a (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
