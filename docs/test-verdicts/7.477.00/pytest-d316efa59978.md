---
item: 7.477.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_processed_stamp.py::test_a_processed_files_copy_carries_its_sources_upload_date
digest: 02dec632efa091bdf5d51a7144d55e0b263261b5e10c4913f29d17f05fc6e42a
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-h
sha: 07e3d7e4e
tree: ef03e12803a51cfe802353fe7f9d32888735fc65
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M2, option C part 1 (the owner's 12-08 decision on the processed/ copies' 90-day clock): each copy of an
archived import file carries its source's upload date (`voc-source-uploaded`, the source's LastModified in UTC), so
the cleanup can delete it on the source's own date. The stamp is part of what is put, digested, compared with a copy
there and read back: a copy there without it (an earlier M2's) stops as `copy_unstamped`, kept; another date or other
bytes as `object_differs`; a source with no date is refused `source_undated`, its read closed. No other family is
stamped.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_processed_stamp.py::test_a_processed_files_copy_carries_its_sources_upload_date
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's staged train 31 tree (25b4f4f77: 698db5706 with its landing fixes), nothing else unstaged. `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

A processed file's copy carries no stamp. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_objects.py
+++ b/voc-datalake/scripts/workspaces/migration_objects.py
@@ -184,1 +184,1 @@
-    return {SOURCE_UPLOADED: uploaded.astimezone(UTC).isoformat()}
+    return {}
```

## Red

```
_________ test_a_processed_files_copy_carries_its_sources_upload_date __________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_processed_stamp.py:61: in test_a_processed_files_copy_carries_its_sources_upload_date
    assert (copied['Metadata'], copied['ContentType']) == ({STAMP: _uploaded(deployment)}, 'text/csv')
E   AssertionError: assert ({}, 'text/csv') == ({'voc-source...}, 'text/csv')
E     
E     At index 0 diff: {} != {'voc-source-uploaded': '2026-12-09T12:00:00+00:00'}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_processed_stamp.py::test_a_processed_files_copy_carries_its_sources_upload_date
============================== 1 failed in 1.27s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_processed_stamp.py::test_a_processed_files_copy_carries_its_sources_upload_date
============================== 1 passed in 1.15s ===============================
```

```
============================== 1 passed in 1.37s ===============================
```

```
============================== 1 passed in 0.87s ===============================
```

## Reasons

- **tests_item**: the copied processed file's metadata is exactly the source's upload date, in UTC, and its content type is kept.
- **real_path**: the migration copy's own `import-processed` step (`scripts/workspaces/migrate_copy.py` through `migration_objects.py`'s `copy_object`, `copy_matches` and `source_stamp`) on moto's versioned import and raw buckets.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree ef03e128 at 07e3d7e4e (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
