---
item: 7.524.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_delta_library.py::test_a_renamed_slug_takes_only_its_old_guards_copy
digest: f0ab0ac6b4a57e1ec8712cc2b73ad1de62673909852023235b517fb7dbadd899
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-h
sha: 688a5a0a4
tree: a543effef35e2650fe5631fe1cc747d900fbf677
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_delta_library.py::test_a_renamed_slug_takes_only_its_old_guards_copy
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 38 tree (ecf475a6b), nothing unstaged. `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

The applied report always carries objects_deleted, empty when no object copy was deleted. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -4415,4 +4415,4 @@
-    return report(m1.READY, outcome=APPLIED, workspace_id=ws, read=read, pages=pages,
-                  expired=_applied(counts, EXPIRED), deleted=_applied(counts, DELETED),
-                  **({OBJECTS_DELETED: gone_objects} if (gone_objects := _applied(counts, OBJECTS_DELETED)) else {}),
-                  **({'waiting': waiting} if (waiting := _applied(counts, DETAIL_WAITING)) else {}), **lock.shown())
+    return report(m1.READY, outcome=APPLIED, workspace_id=ws, read=read, pages=pages,
+                  expired=_applied(counts, EXPIRED), deleted=_applied(counts, DELETED),
+                  **{OBJECTS_DELETED: _applied(counts, OBJECTS_DELETED)},
+                  **({'waiting': waiting} if (waiting := _applied(counts, DETAIL_WAITING)) else {}), **lock.shown())
```

## Red

```
______________ test_a_renamed_slug_takes_only_its_old_guards_copy ______________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_library.py:150: in test_a_renamed_slug_takes_only_its_old_guards_copy
    assert 'objects_deleted' not in report
E   AssertionError: assert 'objects_deleted' not in {'status': 'ready', 'step': 'delta-gone', 'applied': True, 'checked_at': '2026-12-11T12:00:01.063784+00:00', ...}
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_library.py::test_a_renamed_slug_takes_only_its_old_guards_copy
============================== 1 failed in 1.35s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_library.py::test_a_renamed_slug_takes_only_its_old_guards_copy
============================== 1 passed in 1.48s ===============================
```

```
============================== 1 passed in 1.09s ===============================
```

```
============================== 1 passed in 1.36s ===============================
```

## Reasons

- **tests_item**: A renamed slug deletes only the old SLUG# copy (deleted {'library': 1}), the report names no objects_deleted, and every other copy and object stays.
- **real_path**: the migration copy's own delta-gone step for the library (`scripts/workspaces/migrate_copy.py`) and its object delete (`scripts/workspaces/migration_row_objects.py` `delete_row_copy`), on moto with a versioned bucket.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
