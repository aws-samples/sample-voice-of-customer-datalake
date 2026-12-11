---
item: 7.477.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_processed_stamp.py::test_a_copy_there_with_the_sources_date_is_already_the_migrations
digest: 938bdafbb0f662ea030a3f3b13015fcc0d72cc07ea93ac2ddfdfa655701a00fe
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-h
sha: 6e618332404fe6075bbf1cbcaf2d8f9117084e8f
tree: 789524e2c5e9696aa921bf2064c0fa79ab2568e9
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_processed_stamp.py::test_a_copy_there_with_the_sources_date_is_already_the_migrations
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's staged train 31 tree (25b4f4f77: 698db5706 with its landing fixes), nothing else unstaged. `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

A copy there is compared as stamped with the date in its own offset, not UTC, so the migration's own copy is not taken for it. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_objects.py
+++ b/voc-datalake/scripts/workspaces/migration_objects.py
@@ -184,1 +184,1 @@
-    return {SOURCE_UPLOADED: uploaded.astimezone(UTC).isoformat()}
+    return {SOURCE_UPLOADED: uploaded.astimezone(UTC).isoformat(timespec='microseconds')}
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
______ test_a_copy_there_with_the_sources_date_is_already_the_migrations _______
voc-datalake/lambda/shared/test/test_migrate_copy_processed_stamp.py:81: in test_a_copy_there_with_the_sources_date_is_already_the_migrations
    assert report['families']['processed'] == {'read': 1, 'copied': 0, 'already': 1, 'changed': 0}
E   AssertionError: assert {'read': 0, '... 'changed': 0} == {'read': 1, '... 'changed': 0}
E     
E     Omitting 2 identical items, use -vv to show
E     Differing items:
E     {'already': 0} != {'already': 1}
E     {'read': 0} != {'read': 1}
E     Use -v to get more diff
---------------------------- Captured stdout setup -----------------------------
{"level":"INFO","location":"create_default:195","message":"Default created for the migration","timestamp":"2026-12-11 12:00:00,543+0000","service":"test-shared","workspace_id":"ws_01M9JFJY0V61N7Q9H1ETHG1A02"}
------------------------------ Captured log setup ------------------------------
INFO     test-shared:platform_workspaces.py:195 Default created for the migration
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_processed_stamp.py::test_a_copy_there_with_the_sources_date_is_already_the_migrations
============================== 1 failed in 0.79s ===============================
```

## Green

Three runs after restoring (`cmp` equal), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_processed_stamp.py .   [100%]

============================== 1 passed in 0.82s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_processed_stamp.py .   [100%]

============================== 1 passed in 0.78s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_processed_stamp.py .   [100%]

============================== 1 passed in 0.77s ===============================
```

## Reasons

- **tests_item**: a copy already there with the source's date is counted `already`, nothing copied again.
- **real_path**: the migration copy's own `import-processed` step (`scripts/workspaces/migrate_copy.py` through `migration_objects.py`'s `copy_object`, `copy_matches` and `source_stamp`) on moto's versioned import and raw buckets.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree ef03e128 at 07e3d7e4e (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval3/1: train 34's frozen sha (740b2ee67, nothing staged), taken for voc-eval2 (voc-lead's 12:2x ask): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 38's freeze (ecf475a6b, voc-lead's CodeQL fix staged: tree 4bba21ee): train 38's test changes (7.520.00's among them) moved the digest; the test and its Break unchanged. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 48's freeze (6e6183324): its rewrites moved the entry's digest; replayed once at the sha, its own Break, red at its own assertion. The Break above is the recorded one, replayed; the Red and Green above are this run's.
