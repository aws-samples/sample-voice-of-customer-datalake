---
item: 7.409.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py::test_a_held_hold_is_renewed_before_each_write_and_after_each_object
digest: 9000eece50281574d59d137218f8975383faa1fa2650b74f70bd91ff3af07b6d
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-c/author
sha: dd2bfd2a0
tree: 25d6973d9e1b3ac29043c2697a8645dc1185b541
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M2's copy of the projects' objects (the voc-projects wave, P2): each object a project's rows name is copied under default's ws/{d}/ prefix before the row, and the row rewritten to name the copy, e…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py::test_a_held_hold_is_renewed_before_each_write_and_after_each_object
```

## Break

In `voc-datalake/scripts/workspaces/migrate_copy.py` `_move_objects`, the hold's renewal after each object dropped (`renew()` after `_count_object(...)` removed), so the last renewal before the page's rows never happens. In my scratch tree at train 20's frozen sha (23b785e67) with the two staged landing fixes' files copied in from voc-mp-work's index (the tree above, a3dcd59f); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -3190,7 +3190,7 @@
     copy = store.recopy_row_object if store.delta else store.copy_row_object
     for move in dict.fromkeys(moves):
         _count_object(counts, *copy(ws, move, key, renew))
-        renew()
+
 
 
 def _count_object(counts: copier.Counts, outcome: str, digest: str) -> None:
```

## Red

```
_____ test_a_held_hold_is_renewed_before_each_write_and_after_each_object ______
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py:535: in test_a_held_hold_is_renewed_before_each_write_and_after_each_object
    assert asked == [HOLDER] * 10
E   AssertionError: assert ['migration-m...on-m2-obj123'] == ['migration-m...-obj123', ...]
E     
E     Right contains 4 more items, first extra item: 'migration-m2-obj123'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py::test_a_held_hold_is_renewed_before_each_write_and_after_each_object
============================== 1 failed in 1.12s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py::test_a_held_hold_is_renewed_before_each_write_and_after_each_object
============================== 1 passed in 1.18s ===============================
```

```
============================== 1 passed in 0.94s ===============================
```

```
============================== 1 passed in 0.92s ===============================
```

## Reasons

The hold is renewed before each object's write (the engine's ``renew``) and after each object, written or found already, so the last renewal comes before the page's rows: a hold lost there stops the page with its rows unwritten. 7.421.00 renamed this test from ``..._and_once_more_before_the_rows`` and moved the renewal into the loop; voc-lead registered the new name in place of the old entry (train 20). Real path: the migration's own script over moto, the hold counted through the store's renewal, nothing of the rule under test mocked. Not a tautology: the expected renewals are the test's own count over its fixture's objects. Red on this break at its own assertion. Green 3/3 after the restore; no clock or sleep.
- **Re-recorded** by voc-eval/248 on voc-lead's train 21 (at b57e61415) as 7.409.00, for its own evaluator, whose session was not running: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.409.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.409.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 38 (at ecf475a6b) as 7.409.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Replayed** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.409.00, a pick of the carry's seeded audit: the support-change record carried this entry, and its own Break, applied to the files as they are now, is red again at the test's own assertion; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree 25d6973d at dd2bfd2a0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's split of train 62's records (12-15 22:32), which gave voc-eval2 the entries train 62 alone moved.
