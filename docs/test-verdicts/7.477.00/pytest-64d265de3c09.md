---
item: 7.477.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_processed_stamp.py::test_a_copy_there_without_the_sources_date_stops_the_family_and_is_kept[unstamped]
digest: 4264964873e902b27fdcd8c6ce3aab5fc9e6af5e2c7bc555aaadf00c23853746
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-h
sha: 698db5706
tree: 25b4f4f77d93f4c95c05143483be2f1e07a8f1c7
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migrate_copy_processed_stamp.py::test_a_copy_there_without_the_sources_date_stops_the_family_and_is_kept[unstamped]'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's staged train 31 tree (25b4f4f77: 698db5706 with its landing fixes), nothing else unstaged. `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

A copy made before the stamp is never named as one: it stops as a generic difference. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_objects.py
+++ b/voc-datalake/scripts/workspaces/migration_objects.py
@@ -647,1 +647,1 @@
-            unstamped = there_sha == source_sha and unstamped_sha is not None and there_headers == unstamped_sha
+            unstamped = False
```

## Red

```
_ test_a_copy_there_without_the_sources_date_stops_the_family_and_is_kept[unstamped] _
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_processed_stamp.py:98: in test_a_copy_there_without_the_sources_date_stops_the_family_and_is_kept
    assert (report['status'], report.get('reason'), report.get('family')) == ('refused', reason, 'processed')
E   AssertionError: assert ('refused', '..., 'processed') == ('refused', '..., 'processed')
E     
E     At index 1 diff: 'object_differs' != 'copy_unstamped'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_processed_stamp.py::test_a_copy_there_without_the_sources_date_stops_the_family_and_is_kept[unstamped]
============================== 1 failed in 1.05s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_processed_stamp.py::test_a_copy_there_without_the_sources_date_stops_the_family_and_is_kept[unstamped]
============================== 1 passed in 1.01s ===============================
```

```
============================== 1 passed in 0.84s ===============================
```

```
============================== 1 passed in 1.04s ===============================
```

## Reasons

- **tests_item**: a copy there with the source's bytes and headers but no stamp stops the family as `copy_unstamped`, and is kept as it was.
- **real_path**: the migration copy's own `import-processed` step (`scripts/workspaces/migrate_copy.py` through `migration_objects.py`'s `copy_object`, `copy_matches` and `source_stamp`) on moto's versioned import and raw buckets.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
