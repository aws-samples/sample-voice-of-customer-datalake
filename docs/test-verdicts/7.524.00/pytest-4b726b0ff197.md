---
item: 7.524.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_delta_library.py::test_a_store_that_cannot_finish_an_item_stops_before_its_row[unwired]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migrate_copy_delta_library.py::test_a_store_that_cannot_finish_an_item_stops_before_its_row[unwired]'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 38 tree (ecf475a6b), nothing unstaged. `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

A store with no object delete wired answers 'absent' for every object copy instead of refusing. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -230,1 +230,1 @@
-    raise objects.ObjectRefused(move.family, 'object_delete_not_wired')
+    return row_objects.COPY_ABSENT
```

## Red

```
____ test_a_store_that_cannot_finish_an_item_stops_before_its_row[unwired] _____
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_library.py:376: in test_a_store_that_cannot_finish_an_item_stops_before_its_row
    assert (report['status'], report.get('reason')) == ('refused', reason)
E   AssertionError: assert ('ready', None) == ('refused', '...te_not_wired')
E     
E     At index 0 diff: 'ready' != 'refused'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_library.py::test_a_store_that_cannot_finish_an_item_stops_before_its_row[unwired]
============================== 1 failed in 1.12s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_library.py::test_a_store_that_cannot_finish_an_item_stops_before_its_row[unwired]
============================== 1 passed in 1.02s ===============================
```

```
============================== 1 passed in 1.04s ===============================
```

```
============================== 1 passed in 1.02s ===============================
```

## Reasons

- **tests_item**: The unwired store refuses object_delete_not_wired and the item's row copy is kept.
- **real_path**: the migration copy's own delta-gone step for the library (`scripts/workspaces/migrate_copy.py`) and its object delete (`scripts/workspaces/migration_row_objects.py` `delete_row_copy`), on moto with a versioned bucket.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
