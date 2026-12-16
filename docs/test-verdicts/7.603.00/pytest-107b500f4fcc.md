---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_last_check.py::test_a_carry_whose_conditional_put_lost_stops_though_the_copy_reads_as_put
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_last_check.py::test_a_carry_whose_conditional_put_lost_stops_though_the_copy_reads_as_put
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

The conditional put's answer is ignored and only the read-back judged. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_last_check.py
+++ b/voc-datalake/scripts/workspaces/migration_last_check.py
@@ -326,2 +326,1 @@
-    if not store.replace_copy(table, copied, there):
-        return False
+    store.replace_copy(table, copied, there)  # voc-eval2 break
```

## Red

```
__ test_a_carry_whose_conditional_put_lost_stops_though_the_copy_reads_as_put __
<scratch>/voc-datalake/lambda/shared/test/test_migration_last_check.py:324: in test_a_carry_whose_conditional_put_lost_stops_though_the_copy_reads_as_put
    assert _rows(check, world, replace_copy=lost).get('reason') == 'last_check_carry_failed'
E   AssertionError: assert None == 'last_check_carry_failed'
E    +  where None = <built-in method get of dict object at 0xe5751f9a4340>('reason')
E    +    where <built-in method get of dict object at 0xe5751f9a4340> = {'status': 'ready', 'summary': {'tables_checked': 1}, 'carried': [{'kind': 'unsubscribe', 'table': 'voc-participants', 'key': {'pk': 'PERSON#per_1', 'sk': 'META'}, 'recopied': True}]}.get
E    +      where {'status': 'ready', 'summary': {'tables_checked': 1}, 'carried': [{'kind': 'unsubscribe', 'table': 'voc-participants', 'key': {'pk': 'PERSON#per_1', 'sk': 'META'}, 'recopied': True}]} = _rows(<module 'migration_last_check' from '<scratch>/voc-datalake/scripts/workspaces/migration_last_check.py'>, namespace(store=Store(default_holder=<function store_for.<locals>.<lambda> at 0xe5751faa9170>, meta=<function store_fo...NAG3W336VCXDA', participants=dynamodb.Table(name='voc-participants'), workspaces=dynamodb.Table(name='voc-workspaces')), replace_copy=<function test_a_carry_whose_conditional_put_lost_stops_though_the_copy_reads_as_put.<locals>.lost at 0xe5751fb31e80>)
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_last_check.py::test_a_carry_whose_conditional_put_lost_stops_though_the_copy_reads_as_put
============================== 1 failed in 0.87s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_last_check.py::test_a_carry_whose_conditional_put_lost_stops_though_the_copy_reads_as_put
============================== 1 passed in 0.80s ===============================
```

```
============================== 1 passed in 0.82s ===============================
```

```
============================== 1 passed in 0.81s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (the conditional put's answer is ignored and only the read-back judged.).
- **real_path**: it drives the product's own code (migration_last_check.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert _rows(check, world, replace_copy=lost).get('reason') == 'last_check_carry_failed' fails: ready
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree a760b4aa at a6d0f373d (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
