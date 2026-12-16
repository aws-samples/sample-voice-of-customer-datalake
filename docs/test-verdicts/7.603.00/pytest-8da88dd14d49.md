---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_last_check.py::test_the_hold_is_renewed_before_each_page_of_the_members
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_last_check.py::test_the_hold_is_renewed_before_each_page_of_the_members
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

The hold is no longer renewed before each page of a lost member's audit read. (Refitted on the carried tree: The renewal moved from a filter before the call into membership_ended's before_page hook (partial(_renewed, renew)); the pre-judge broke the same rule before the line moved.) In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_last_check.py
+++ b/voc-datalake/scripts/workspaces/migration_last_check.py
@@ -389,1 +389,1 @@
-        ended = [sub for sub in lost if store.membership_ended(ws, sub, partial(_renewed, renew))]
+        ended = [sub for sub in lost if store.membership_ended(ws, sub, lambda: None)]  # voc-eval2 break
```

## Red

```
___________ test_the_hold_is_renewed_before_each_page_of_the_members ___________
<scratch>/voc-datalake/lambda/shared/test/test_migration_last_check.py:531: in test_the_hold_is_renewed_before_each_page_of_the_members
    assert check.last_check_members(lost, world.ws, lambda: next(calls, False)) == {'status': 'refused',
E   AssertionError: assert {'status': 'r...: ['sub-eve']} == {'status': 'r...: 'lock_lost'}
E     
E     Differing items:
E     {'status': 'ready'} != {'status': 'refused'}
E     Left contains 2 more items:
E     {'members_removed_in_default': ['sub-eve'], 'summary': {'members_checked': 2}}
E     Right contains 1 more item:
E     {'reason': 'lock_lost'}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_last_check.py::test_the_hold_is_renewed_before_each_page_of_the_members
============================== 1 failed in 0.83s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_last_check.py::test_the_hold_is_renewed_before_each_page_of_the_members
============================== 1 passed in 0.78s ===============================
```

```
============================== 1 passed in 0.78s ===============================
```

```
============================== 1 passed in 0.81s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (the hold is no longer renewed before each page of a lost member's audit read. (Refitted on the carried tree: The renewal moved from a filter before the call into membership_ended's before_page hook (partial(_renewed, renew)); the pre-judge broke the same rule before the line moved.)).
- **real_path**: it drives the product's own code (migration_last_check.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: the third assert check.last_check_members(lost, ...) == {'status': 'refused', 'reason': 'lock_lost'} fails: ready
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree a760b4aa at a6d0f373d (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
