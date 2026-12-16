---
item: 7.524.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_delta_library.py::test_an_item_copy_no_longer_the_migrations_stops_the_family_before_any_delete[migrated-at]
digest: 54483c5b55a123842de0e6a1a48e6a81511eff0c9ac9d6dc871d43970987d086
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-h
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

3h-M3, M3's delta for `library` (7.552.00, voc-lead's 09:36 12-09 (4)), with M3's first S3 delete: a gone item's
row copy goes last, after its passages' copies (with tombstones) and its two objects' copies; before them an `ITEM#`
id with no item shape is refused (`malformed_id`), the deployment's passages are read again (any left:
`delta_gone_chunks_kept`) and the item's copy read again (`family_differs`). An object's copy is deleted with every
version and marker (`migration_row_objects.delete_row_copy`), only exactly `ws/{d}/{source}` and only while its source
has none standing, each delete recorded contentless (`pending`, then `deleted`) and settled by the item's next run.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migrate_copy_delta_library.py::test_an_item_copy_no_longer_the_migrations_stops_the_family_before_any_delete[migrated-at]'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 38 tree (ecf475a6b), nothing unstaged. `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

The item copy's re-read no longer compares migrated_at, so a copy written again since the walk is still taken for the migration's copy read (Refitted at train 39, b00a9ee68: the copy's re-read is shared with the personas' (7.531.00).) In the scratch tree:

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -4715,8 +4715,7 @@
     """``copy`` read again, strongly consistent: still the migration's copy the page read (its ``migrated_at`` and
     ``migrated_from``), else FamilyDiffers (gone, or written since); the row as read."""
     there = store.read_copy(table, copy)
-    if there is None or there.get(copier.MIGRATED_AT) != copy.get(copier.MIGRATED_AT) or (
-            there.get(copier.MIGRATED_FROM) != copy.get(copier.MIGRATED_FROM)):
+    if there is None or there.get(copier.MIGRATED_FROM) != copy.get(copier.MIGRATED_FROM):
         raise copier.FamilyDiffers(family)
     return dict(there)
 
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_library.py F     [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_delta_library.py:309: in test_an_item_copy_no_longer_the_migrations_stops_the_family_before_any_delete
E   AssertionError: assert ('ready', None, None) == ('refused', '...s', 'library')
E     
E     At index 0 diff: 'ready' != 'refused'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_delta_library.py::test_an_item_copy_no_longer_the_migrations_stops_the_family_before_any_delete[migrated-at]
========================= 1 failed, 1 warning in 1.41s =========================
```

## Green

After `migrate_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_library.py .     [100%]
========================= 1 passed, 1 warning in 1.23s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_library.py .     [100%]
========================= 1 passed, 1 warning in 1.26s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_library.py .     [100%]
========================= 1 passed, 1 warning in 1.26s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **tests_item**: An item copy whose migrated_at changed since the walk stops the family family_differs, every object and passage kept.
- **real_path**: the migration copy's own delta-gone step for the library (`scripts/workspaces/migrate_copy.py`) and its object delete (`scripts/workspaces/migration_row_objects.py` `delete_row_copy`), on moto with a versioned bucket.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at dd2bfd2a0, tree 25d6973d), for its own evaluator, voc-eval2: train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
