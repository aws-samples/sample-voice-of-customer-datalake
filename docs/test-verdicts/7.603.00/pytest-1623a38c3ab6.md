---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_last_check.py::test_an_erasure_that_deleted_both_sides_is_a_note_gone_both_sides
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_last_check.py::test_an_erasure_that_deleted_both_sides_is_a_note_gone_both_sides
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

A recorded copy gone from both sides is no longer noted. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_last_check.py
+++ b/voc-datalake/scripts/workspaces/migration_last_check.py
@@ -286,1 +286,1 @@
-        if count > gone:
+        if False:  # voc-eval2 break
```

## Red

```
______ test_an_erasure_that_deleted_both_sides_is_a_note_gone_both_sides _______
<scratch>/voc-datalake/lambda/shared/test/test_migration_last_check.py:175: in test_an_erasure_that_deleted_both_sides_is_a_note_gone_both_sides
    assert _rows(check, world) == {'status': 'ready', 'summary': {'tables_checked': 1},
E   AssertionError: assert {'status': 'r..._checked': 1}} == {'status': 'r...icipants': 1}}
E     
E     Omitting 2 identical items, use -vv to show
E     Right contains 1 more item:
E     {'gone_both_sides': {'participants': 1}}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_last_check.py::test_an_erasure_that_deleted_both_sides_is_a_note_gone_both_sides
============================== 1 failed in 0.85s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_last_check.py::test_an_erasure_that_deleted_both_sides_is_a_note_gone_both_sides
============================== 1 passed in 0.80s ===============================
```

```
============================== 1 passed in 0.78s ===============================
```

```
============================== 1 passed in 0.81s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (a recorded copy gone from both sides is no longer noted.).
- **real_path**: it drives the product's own code (migration_last_check.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert _rows(check, world) == {..., 'gone_both_sides': {'participants': 1}} fails: no note
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree a760b4aa at a6d0f373d (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
