---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_last_check.py::test_only_a_persons_row_of_the_participants_is_an_unsubscribe
digest: 6603b66fd97180488eca43425dc5d2b254c2bbb24ca2a8a44a1b1b46b692269c
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/3g3c
sha: a6d0f373d
tree: a760b4aa18a9285824a69b6e20a335b9908f3938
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_last_check.py::test_only_a_persons_row_of_the_participants_is_an_unsubscribe
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

Any META row of the participants, a list's too, can be an unsubscribe. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_last_check.py
+++ b/voc-datalake/scripts/workspaces/migration_last_check.py
@@ -110,1 +110,1 @@
-    if not str(copied.get('pk', '')).split('#', 2)[-1].startswith(PERSON_PREFIX):   # WS#{d}#PERSON#{id}
+    if False:  # voc-eval2 break
```

## Red

```
________ test_only_a_persons_row_of_the_participants_is_an_unsubscribe _________
<scratch>/voc-datalake/lambda/shared/test/test_migration_last_check.py:292: in test_only_a_persons_row_of_the_participants_is_an_unsubscribe
    assert _rows(check, world).get('reason') == 'last_check_differs'
E   AssertionError: assert None == 'last_check_differs'
E    +  where None = <built-in method get of dict object at 0xf1fe656f5d40>('reason')
E    +    where <built-in method get of dict object at 0xf1fe656f5d40> = {'status': 'ready', 'summary': {'tables_checked': 1}, 'carried': [{'kind': 'unsubscribe', 'table': 'voc-participants', 'key': {'pk': 'LIST#lst_1', 'sk': 'META'}, 'recopied': True}]}.get
E    +      where {'status': 'ready', 'summary': {'tables_checked': 1}, 'carried': [{'kind': 'unsubscribe', 'table': 'voc-participants', 'key': {'pk': 'LIST#lst_1', 'sk': 'META'}, 'recopied': True}]} = _rows(<module 'migration_last_check' from '<scratch>/voc-datalake/scripts/workspaces/migration_last_check.py'>, namespace(store=Store(default_holder=<function store_for.<locals>.<lambda> at 0xf1fe657f9010>, meta=<function store_fo...DCVC548N76CA8', participants=dynamodb.Table(name='voc-participants'), workspaces=dynamodb.Table(name='voc-workspaces')))
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_last_check.py::test_only_a_persons_row_of_the_participants_is_an_unsubscribe
============================== 1 failed in 0.83s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_last_check.py::test_only_a_persons_row_of_the_participants_is_an_unsubscribe
============================== 1 passed in 0.81s ===============================
```

```
============================== 1 passed in 0.83s ===============================
```

```
============================== 1 passed in 0.84s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (any META row of the participants, a list's too, can be an unsubscribe.).
- **real_path**: it drives the product's own code (migration_last_check.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: the first assert _rows(check, world).get('reason') == 'last_check_differs' fails: the list's row is carried, ready
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree a760b4aa at a6d0f373d (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
