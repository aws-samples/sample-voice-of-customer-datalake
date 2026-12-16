---
item: 7.409.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py::test_each_object_is_copied_before_the_row_that_names_it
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py::test_each_object_is_copied_before_the_row_that_names_it
```

## Break

A page's row objects are copied after the rows that name them, not before.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -3116,7 +3116,6 @@
     for name, rows in by_family.items():
         # The objects first (P2, P4: each reached by default's prefix sweep, rows or not), so every row put after, a
         # registered item row too, names a copy that is there.
-        _move_objects(store, ws, moves.get(name, ()), key, families[name], renew)
         _register_before(writes, ws, at, rows, families[name], registered, links, library)
         # Listed first, as the stores do: no copied row default's hard delete cannot find (M2 #4, #5, #6).
         listed_in = copier.listing_table(table, name)
@@ -3126,6 +3126,7 @@
                          existing=lambda item: store.read_copy(table, item),
                          replace=partial(writes.replace_copy, table) if store.delta else None,
                          **({'transform': transforms[name]} if name in transforms else {}))
+        _move_objects(store, ws, moves.get(name, ()), key, families[name], renew)  # voc-eval break
     renew()  # and still this run's before the checkpoint
     store.put_checkpoint(
         copier.checkpoint_row(ws, table, walked, families, after, pages=page, release=m1.checkout_version(), at=at),
```

## Red

```
___________ test_each_object_is_copied_before_the_row_that_names_it ____________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py:151: in test_each_object_is_copied_before_the_row_that_names_it
    assert order.index(f'object {AVATAR}') < order.index('row PERSONA#per_1')
E   AssertionError: assert 5 < 1
E    +  where 5 = <built-in method index of list object at 0xe0fbd1ee5c00>('object avatars/per_1/0123456789abcdef01234567.jpeg')
E    +    where <built-in method index of list object at 0xe0fbd1ee5c00> = ['row META', 'row PERSONA#per_1', 'row PRODUCT_DOC#doc_1', 'row PROTOTYPE#doc_2', 'row proj_1', 'object avatars/per_1/0123456789abcdef01234567.jpeg', ...].index
E    +  and   1 = <built-in method index of list object at 0xe0fbd1ee5c00>('row PERSONA#per_1')
E    +    where <built-in method index of list object at 0xe0fbd1ee5c00> = ['row META', 'row PERSONA#per_1', 'row PRODUCT_DOC#doc_1', 'row PROTOTYPE#doc_2', 'row proj_1', 'object avatars/per_1/0123456789abcdef01234567.jpeg', ...].index
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py::test_each_object_is_copied_before_the_row_that_names_it
============================== 1 failed in 1.27s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py::test_each_object_is_copied_before_the_row_that_names_it
============================== 1 passed in 1.05s ===============================
```

```
============================== 1 passed in 0.95s ===============================
```

```
============================== 1 passed in 0.98s ===============================
```

## Reasons

`test_each_object_is_copied_before_the_row_that_names_it`: as its name says. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (5 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's rebuilt commit and its carries (voc-eval3's lines in voc-lead.md, 12-06 14:35 to 12-07 06:59) and run again here.
- **Re-recorded** by voc-eval3/1: train 20's frozen sha (23b785e67) with its two staged landing fixes (tree a3dcd59f): the entry moved with 7.421.00's and the fixes' edits; the verdict's own multi-hunk break applied again by its hunks' exact context (their line numbers moved) The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 21 (at b57e61415) as 7.409.00, for its own evaluator (voc-eval3, the Mac's 16:36: landings first): a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, each of its hunks applied in turn to the file as it is now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.409.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, each of its hunks applied in turn to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.409.00: a later carry rewrote the lines the earlier verdict's break edited, so the Break is that same bug refitted to the code as it is now. The Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 38 (at ecf475a6b) as 7.409.00: a later carry edited this test's file or its chain, which moved its digest, and the earlier verdict's Break no longer applies to the code as it is now (2 hunks). The Break is that rule broken the same way at its current place; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.409.00, as (A): train 47's carry of this entry was reverted with its support-change record, and its earlier verdict's Break no longer places on the code as it is now (2 hunks). The Break is that rule broken at its current place; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree 25d6973d at dd2bfd2a0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's split of train 62's records (12-15 22:32), which gave voc-eval2 the entries train 62 alone moved.
