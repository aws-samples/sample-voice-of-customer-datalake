---
item: 7.477.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_processed_stamp.py::test_a_copy_of_other_bytes_without_a_stamp_is_never_taken_for_an_earlier_copy
digest: 2d1e4e77149328a701d355fec9b026207366f148440bdc4814050cbb666b7adc
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-h
sha: ecf475a6b9eed8a5a65f6e4417f2c42d4dfe362c
tree: 4bba21eed95d3a62f8bb4655ec2d07238d9102fa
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_processed_stamp.py::test_a_copy_of_other_bytes_without_a_stamp_is_never_taken_for_an_earlier_copy
```

## Break

In `voc-datalake/scripts/workspaces/migration_objects.py`, `unstamped = there_sha == source_sha and unstamped_sha is not None and there_headers == unstamped_sha` became `unstamped = unstamped_sha is not None and there_headers == unstamped_sha  # voc-eval3 break`. In my scratch tree at train 32's frozen sha (07e3d7e4e) with the landing fixes staged (tree 5f4804ab, the staged files copied in and checked equal to the index); restored and checked byte for byte. Taken for voc-eval (the Mac's 04:22).

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_objects.py b/voc-datalake/scripts/workspaces/migration_objects.py
--- a/voc-datalake/scripts/workspaces/migration_objects.py
+++ b/voc-datalake/scripts/workspaces/migration_objects.py
@@ -644,7 +644,7 @@
     there_headers = headers_digest(_headers(there), _tags(s3, bucket, target))
     if there_sha != source_sha or there_headers != header_sha:
         if not changed_ok:
-            unstamped = there_sha == source_sha and unstamped_sha is not None and there_headers == unstamped_sha
+            unstamped = unstamped_sha is not None and there_headers == unstamped_sha  # voc-eval3 break
             raise ObjectDiffers(family, COPY_UNSTAMPED if unstamped else None)
         return Copied(CHANGED, there_sha, there_headers), etag
     return Copied(ALREADY, there_sha, header_sha), etag
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_ test_a_copy_of_other_bytes_without_a_stamp_is_never_taken_for_an_earlier_copy _
voc-datalake/lambda/shared/test/test_migrate_copy_processed_stamp.py:109: in test_a_copy_of_other_bytes_without_a_stamp_is_never_taken_for_an_earlier_copy
    _stops_and_is_kept(script, deployment, b'id,text\n2,other\n', {}, 'object_differs')
voc-datalake/lambda/shared/test/test_migrate_copy_processed_stamp.py:92: in _stops_and_is_kept
    assert (report['status'], report.get('reason'), report.get('family')) == ('refused', reason, 'processed')
E   AssertionError: assert ('refused', '..., 'processed') == ('refused', '..., 'processed')
E     
E     At index 1 diff: 'copy_unstamped' != 'object_differs'
E     Use -v to get more diff
---------------------------- Captured stdout setup -----------------------------
{"level":"INFO","location":"create_default:195","message":"Default created for the migration","timestamp":"2026-12-10 12:00:00,516+0000","service":"test-shared","workspace_id":"ws_01M9FX6701NFT7TFNCQMGSJMA1"}
------------------------------ Captured log setup ------------------------------
INFO     test-shared:platform_workspaces.py:195 Default created for the migration
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_processed_stamp.py::test_a_copy_of_other_bytes_without_a_stamp_is_never_taken_for_an_earlier_copy
============================== 1 failed in 0.75s ===============================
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

============================== 1 passed in 0.74s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_processed_stamp.py .   [100%]

============================== 1 passed in 0.73s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_processed_stamp.py .   [100%]

============================== 1 passed in 0.76s ===============================
```

## Reasons

Other bytes without a stamp: not an earlier copy of this source but another object, ``object_differs``. Real path: M2's import-processed copy step (scripts/workspaces/migrate_copy.py, migration_objects.py) over moto's buckets; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. The three tests 7.485.00 split out of this item's stop test, each given a break of its own rule here.
- **Re-recorded** by voc-eval3/1: train 34's frozen sha (740b2ee67, nothing staged): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 38's freeze (ecf475a6b, voc-lead's CodeQL fix staged: tree 4bba21ee): train 38's test changes (7.520.00's among them) moved the digest; the test and its Break unchanged. The Break above is the recorded one, replayed; the Red and Green above are this run's.
