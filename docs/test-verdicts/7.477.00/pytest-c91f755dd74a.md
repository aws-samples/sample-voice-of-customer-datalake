---
item: 7.477.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_processed_stamp.py::test_a_copy_stamped_with_another_date_is_never_taken_for_the_migrations
digest: d74655373fb1db6a42181cc35021b00dd50a60f6900bf40d265a8bc02125ae2d
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-h
sha: 688a5a0a4dc7564504f96338befcc35e1d51dfd1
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

3h-M2, option C part 1 (the owner's 12-08 decision on the processed/ copies' 90-day clock): each copy of an archived import file carries its source's upload date, so the cleanup can delete it on the…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_processed_stamp.py::test_a_copy_stamped_with_another_date_is_never_taken_for_the_migrations
```

## Break

In `voc-datalake/scripts/workspaces/migration_objects.py`, `unstamped = there_sha == source_sha and unstamped_sha is not None and there_headers == unstamped_sha` became `unstamped = there_sha == source_sha and unstamped_sha is not None  # voc-eval3 break`. In my scratch tree at train 32's frozen sha (07e3d7e4e) with the landing fixes staged (tree 5f4804ab, the staged files copied in and checked equal to the index); restored and checked byte for byte. Taken for voc-eval (the Mac's 04:22).

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_objects.py b/voc-datalake/scripts/workspaces/migration_objects.py
--- a/voc-datalake/scripts/workspaces/migration_objects.py
+++ b/voc-datalake/scripts/workspaces/migration_objects.py
@@ -644,7 +644,7 @@
     there_headers = headers_digest(_headers(there), _tags(s3, bucket, target))
     if there_sha != source_sha or there_headers != header_sha:
         if not changed_ok:
-            unstamped = there_sha == source_sha and unstamped_sha is not None and there_headers == unstamped_sha
+            unstamped = there_sha == source_sha and unstamped_sha is not None  # voc-eval3 break
             raise ObjectDiffers(family, COPY_UNSTAMPED if unstamped else None)
         return Copied(CHANGED, there_sha, there_headers), etag
     return Copied(ALREADY, there_sha, header_sha), etag
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
___ test_a_copy_stamped_with_another_date_is_never_taken_for_the_migrations ____
voc-datalake/lambda/shared/test/test_migrate_copy_processed_stamp.py:103: in test_a_copy_stamped_with_another_date_is_never_taken_for_the_migrations
    _stops_and_is_kept(script, deployment, b'id,text\n1,good\n', {STAMP: '2020-01-01T00:00:00+00:00'},
voc-datalake/lambda/shared/test/test_migrate_copy_processed_stamp.py:92: in _stops_and_is_kept
    assert (report['status'], report.get('reason'), report.get('family')) == ('refused', reason, 'processed')
E   AssertionError: assert ('refused', '..., 'processed') == ('refused', '..., 'processed')
E     
E     At index 1 diff: 'copy_unstamped' != 'object_differs'
E     Use -v to get more diff
---------------------------- Captured stdout setup -----------------------------
{"level":"INFO","location":"create_default:195","message":"Default created for the migration","timestamp":"2026-12-11 12:00:00,587+0000","service":"test-shared","workspace_id":"ws_01M9JFJY27ESHAM69S2QQM0K30"}
------------------------------ Captured log setup ------------------------------
INFO     test-shared:platform_workspaces.py:195 Default created for the migration
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_processed_stamp.py::test_a_copy_stamped_with_another_date_is_never_taken_for_the_migrations
============================== 1 failed in 0.84s ===============================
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

============================== 1 passed in 0.83s ===============================
```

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

============================== 1 passed in 0.80s ===============================
```

## Reasons

The source's bytes stamped with another date: another object, ``object_differs``. Real path: M2's import-processed copy step (scripts/workspaces/migrate_copy.py, migration_objects.py) over moto's buckets; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. The three tests 7.485.00 split out of this item's stop test, each given a break of its own rule here.
- **Re-recorded** by voc-eval3/1: train 34's frozen sha (740b2ee67, nothing staged): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 38's freeze (ecf475a6b, voc-lead's CodeQL fix staged: tree 4bba21ee): train 38's test changes (7.520.00's among them) moved the digest; the test and its Break unchanged. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
