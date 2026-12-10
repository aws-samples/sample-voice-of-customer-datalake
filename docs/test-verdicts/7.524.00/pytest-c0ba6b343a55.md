---
item: 7.524.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_delta_library.py::test_the_library_is_applied_and_its_stop_is_named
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_delta_library.py::test_the_library_is_applied_and_its_stop_is_named
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 38 tree (ecf475a6b), nothing unstaged. `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

The verdict's unplaced check no longer exempts 'library#chunks_kept', so that count reads as an unplaced family. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -3424,3 +3424,3 @@
-    unplaced = {family: count for family, count in gone.items()
-                if not family.endswith((NO_TTL, PINS_KEPT, CHUNKS_KEPT))
-                and (family in GONE_UNPLACED or family not in GONE_POLICY)}
+    unplaced = {family: count for family, count in gone.items()
+                if not family.endswith((NO_TTL, PINS_KEPT))
+                and (family in GONE_UNPLACED or family not in GONE_POLICY)}
```

## Red

```
______________ test_the_library_is_applied_and_its_stop_is_named _______________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_library.py:409: in test_the_library_is_applied_and_its_stop_is_named
    assert script.gone_verdict({'library#chunks_kept': 1}) == {
E   AssertionError: assert {'reason': 'd...nks_kept': 1}} == {'reason': 'd...nks_kept': 1}}
E     
E     Omitting 1 identical items, use -vv to show
E     Differing items:
E     {'reason': 'delta_gone_unplaced'} != {'reason': 'delta_gone_chunks_kept'}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_library.py::test_the_library_is_applied_and_its_stop_is_named
============================== 1 failed in 0.52s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_library.py::test_the_library_is_applied_and_its_stop_is_named
============================== 1 passed in 0.48s ===============================
```

```
============================== 1 passed in 0.65s ===============================
```

```
============================== 1 passed in 0.46s ===============================
```

## Reasons

- **tests_item**: library is applied and gone_verdict names the chunks-kept stop delta_gone_chunks_kept, after source-gone and pins-kept.
- **real_path**: the migration copy's own delta-gone step for the library (`scripts/workspaces/migrate_copy.py`) and its object delete (`scripts/workspaces/migration_row_objects.py` `delete_row_copy`), on moto with a versioned bucket.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
