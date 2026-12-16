---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_last_check.py::test_the_hold_is_renewed_before_the_walk_and_before_each_carry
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_last_check.py::test_the_hold_is_renewed_before_the_walk_and_before_each_carry
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

The hold is no longer renewed before a carry is written. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_last_check.py
+++ b/voc-datalake/scripts/workspaces/migration_last_check.py
@@ -322,2 +322,1 @@
-    _renewed(renew)
-    table, copied, there = str(carry['table']), carry['copied'], carry['there']
+    table, copied, there = str(carry['table']), carry['copied'], carry['there']  # voc-eval2 break
```

## Red

```
________ test_the_hold_is_renewed_before_the_walk_and_before_each_carry ________
<scratch>/voc-datalake/lambda/shared/test/test_migration_last_check.py:348: in test_the_hold_is_renewed_before_the_walk_and_before_each_carry
    assert _rows(check, world, lambda: not scanned, scan_page=counted_scan) == {'status': 'refused',
E   AssertionError: assert {'status': 'r...pied': True}]} == {'status': 'r...: 'lock_lost'}
E     
E     Differing items:
E     {'status': 'ready'} != {'status': 'refused'}
E     Left contains 2 more items:
E     {'carried': [{'key': {'pk': 'PERSON#per_1', 'sk': 'META'},
E                   'kind': 'unsubscribe',
E                   'recopied': True,...
E     
E     ...Full output truncated, use '-vv' to show
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_last_check.py::test_the_hold_is_renewed_before_the_walk_and_before_each_carry
============================== 1 failed in 0.92s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_last_check.py::test_the_hold_is_renewed_before_the_walk_and_before_each_carry
============================== 1 passed in 0.84s ===============================
```

```
============================== 1 passed in 0.85s ===============================
```

```
============================== 1 passed in 0.82s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (the hold is no longer renewed before a carry is written.).
- **real_path**: it drives the product's own code (migration_last_check.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: the second assert _rows(check, world, lambda: not scanned, scan_page=counted_scan) == {'status': 'refused', 'reason': 'lock_lost'} fails: ready, carried
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree a760b4aa at a6d0f373d (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
