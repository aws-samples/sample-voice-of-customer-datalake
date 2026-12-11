---
item: 7.524.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_delta_library.py::test_the_library_is_applied_and_its_stop_is_named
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_delta_library.py::test_the_library_is_applied_and_its_stop_is_named
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 38 tree (ecf475a6b), nothing unstaged. `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

The verdict's unplaced check no longer exempts 'library#chunks_kept', so that count reads as an unplaced family (Refitted at train 39, b00a9ee68: the unplaced rule's line gained the personas' `NOT_A_PERSONA` (7.531.00).) (Refitted at train 47's (A), 688a5a0a4: gone_verdict's unplaced rule gained NOT_A_ROUTE and PROJECT_DELETING; CHUNKS_KEPT is taken out of its exemptions as before (reflowed so the comprehension's first line changes).) In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -3794,3 +3794,3 @@
-    unplaced = {family: count for family, count in gone.items()
-                if not family.endswith((NO_TTL, PINS_KEPT, CHUNKS_KEPT, NOT_A_PERSONA, NOT_A_ROUTE, PROJECT_DELETING))
-                and (family in GONE_UNPLACED or family not in GONE_POLICY)}
+    unplaced = {family: count for family, count in gone.items() if not family.endswith(
+                    (NO_TTL, PINS_KEPT, NOT_A_PERSONA, NOT_A_ROUTE, PROJECT_DELETING))
+                and (family in GONE_UNPLACED or family not in GONE_POLICY)}
```

## Red

```
______________ test_the_library_is_applied_and_its_stop_is_named _______________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_library.py:408: in test_the_library_is_applied_and_its_stop_is_named
    assert script.gone_verdict({'library#chunks_kept': 1}) == {
E   AssertionError: assert {'reason': 'd...nks_kept': 1}} == {'reason': 'd...nks_kept': 1}}
E     
E     Omitting 1 identical items, use -vv to show
E     Differing items:
E     {'reason': 'delta_gone_unplaced'} != {'reason': 'delta_gone_chunks_kept'}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_library.py::test_the_library_is_applied_and_its_stop_is_named
============================== 1 failed in 0.50s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_library.py::test_the_library_is_applied_and_its_stop_is_named
============================== 1 passed in 0.46s ===============================
```

```
============================== 1 passed in 0.45s ===============================
```

```
============================== 1 passed in 0.44s ===============================
```

## Reasons

- **tests_item**: library is applied and gone_verdict names the chunks-kept stop delta_gone_chunks_kept, after source-gone and pins-kept.
- **real_path**: the migration copy's own delta-gone step for the library (`scripts/workspaces/migrate_copy.py`) and its object delete (`scripts/workspaces/migration_row_objects.py` `delete_row_copy`), on moto with a versioned bucket.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
