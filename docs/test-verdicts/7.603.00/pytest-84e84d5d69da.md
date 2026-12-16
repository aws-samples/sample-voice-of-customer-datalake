---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_rollback_compare.py::test_a_lost_hold_is_the_parts_own_stop
digest: 1a8807ce45d0d5ba57ee7b337cf74f647d98fa6611cbb27e158962c65b6eca61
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_rollback_compare.py::test_a_lost_hold_is_the_parts_own_stop
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

A part's lock_lost refusal is ignored and the comparison goes on to the later parts, ending ready instead of stopping named by that part. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_rollback_compare.py
+++ b/voc-datalake/scripts/workspaces/migration_rollback_compare.py
@@ -376,1 +376,1 @@
-        if answer.get('status') != verify.READY:
+        if answer.get('status') != verify.READY and answer.get('reason') != verify.LOCK_LOST: # voc-eval2 break
```

## Red

```
____________________ test_a_lost_hold_is_the_parts_own_stop ____________________
<scratch>/voc-datalake/lambda/shared/test/test_migration_rollback_compare.py:127: in test_a_lost_hold_is_the_parts_own_stop
    assert answer == {'status': 'refused', 'reason': 'lock_lost', 'compare_step': 'members'}
E   AssertionError: assert {'status': 'r...checked': 1}}} == {'status': 'r...p': 'members'}
E     
E     Differing items:
E     {'status': 'ready'} != {'status': 'refused'}
E     Left contains 1 more item:
E     {'summary': {'members': {},
E                  'projects': {},
E                  'rows': {'rows_checked': 1},...
E     
E     ...Full output truncated, use '-vv' to show
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_rollback_compare.py::test_a_lost_hold_is_the_parts_own_stop
============================== 1 failed in 0.43s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_rollback_compare.py::test_a_lost_hold_is_the_parts_own_stop
============================== 1 passed in 0.40s ===============================
```

```
============================== 1 passed in 0.40s ===============================
```

```
============================== 1 passed in 0.39s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (a part's lock_lost refusal is ignored and the comparison goes on to the later parts, ending ready instead of stopping named by that part.).
- **real_path**: it drives the product's own code (migration_rollback_compare.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert answer == {'status': 'refused', 'reason': 'lock_lost', 'compare_step': 'members'}
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree a760b4aa at a6d0f373d (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
