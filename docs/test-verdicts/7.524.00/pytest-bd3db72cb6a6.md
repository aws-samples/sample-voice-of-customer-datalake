---
item: 7.524.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_delta_library.py::test_an_item_copy_no_longer_the_migrations_stops_the_family_before_any_delete[migrated-at]
digest: e43a43d999274e4f45d79e1be15b4964e8ec67ce901a00da8c34420b2ab7b3a2
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-h
sha: ecf475a6b
tree: 7b539b1bc82e967b38624ea3acf004e3bd66d62a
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

The item copy's re-read no longer compares migrated_at, so a copy written again since the walk is still taken for the migration's copy read. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -3696,3 +3696,2 @@
-    if there is None or there.get(copier.MIGRATED_AT) != copy.get(copier.MIGRATED_AT) or (
-            there.get(copier.MIGRATED_FROM) != source):
-        raise copier.FamilyDiffers('library')
+    if there is None or there.get(copier.MIGRATED_FROM) != source:
+        raise copier.FamilyDiffers('library')
```

## Red

```
_ test_an_item_copy_no_longer_the_migrations_stops_the_family_before_any_delete[migrated-at] _
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_library.py:310: in test_an_item_copy_no_longer_the_migrations_stops_the_family_before_any_delete
    assert (report['status'], report.get('reason'), report.get('family')) == ('refused', 'family_differs', 'library')
E   AssertionError: assert ('ready', None, None) == ('refused', '...s', 'library')
E     
E     At index 0 diff: 'ready' != 'refused'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_library.py::test_an_item_copy_no_longer_the_migrations_stops_the_family_before_any_delete[migrated-at]
============================== 1 failed in 1.29s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_library.py::test_an_item_copy_no_longer_the_migrations_stops_the_family_before_any_delete[migrated-at]
============================== 1 passed in 1.02s ===============================
```

```
============================== 1 passed in 1.01s ===============================
```

```
============================== 1 passed in 1.07s ===============================
```

## Reasons

- **tests_item**: An item copy whose migrated_at changed since the walk stops the family family_differs, every object and passage kept.
- **real_path**: the migration copy's own delta-gone step for the library (`scripts/workspaces/migrate_copy.py`) and its object delete (`scripts/workspaces/migration_row_objects.py` `delete_row_copy`), on moto with a versioned bucket.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
