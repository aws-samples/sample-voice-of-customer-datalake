---
item: 7.485.01
test: voc-datalake/lambda/shared/test/test_migration_processed_expiry.py::test_taking_a_marker_off_brings_back_the_upload_it_hid
digest: 8140ce2d51803780183ec9e4badac54e513525b94c31185530c4917b3904f351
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

Option C part 2's settle, as the carry's review of 7.478.00 asked (voc-lead's 23:03): a delete's record names its marker, so a later run can take it off an upload it hid; a record a stop left open is…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_processed_expiry.py::test_taking_a_marker_off_brings_back_the_upload_it_hid
```

## Break

In `voc-datalake/scripts/workspaces/migration_processed_expiry.py`, `s3.delete_object(Bucket=bucket, Key=key, VersionId=marker)` became `s3.delete_object(Bucket=bucket, Key=key)  # voc-eval3 break`. In my scratch tree at train 32's frozen sha (07e3d7e4e) with the landing fixes staged (tree 5f4804ab, the staged files copied in and checked equal to the index); restored and checked byte for byte. Taken for voc-eval (the Mac's 04:22).

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_processed_expiry.py b/voc-datalake/scripts/workspaces/migration_processed_expiry.py
--- a/voc-datalake/scripts/workspaces/migration_processed_expiry.py
+++ b/voc-datalake/scripts/workspaces/migration_processed_expiry.py
@@ -158,7 +158,7 @@
         raise objects.ObjectRefused(PROCESSED, OUTSIDE_THE_COPIES)
     if not marker or marker == 'null':
         raise objects.ObjectRefused(PROCESSED, COPY_UNVERSIONED)
-    s3.delete_object(Bucket=bucket, Key=key, VersionId=marker)
+    s3.delete_object(Bucket=bucket, Key=key)  # voc-eval3 break
 
 
 #: An open record left open by the settle: a marker it does not name over a version written since the read, or the
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
____________ test_taking_a_marker_off_brings_back_the_upload_it_hid ____________
voc-datalake/lambda/shared/test/test_migration_processed_expiry.py:388: in test_taking_a_marker_off_brings_back_the_upload_it_hid
    assert (_current(s3, key), _versions(s3, key)) == (b'landed', ([b'landed', b'x'], 0))
E   AssertionError: assert (None, ([b'landed', b'x'], 2)) == (b'landed', (...d', b'x'], 0))
E     
E     At index 0 diff: None != b'landed'
E     Use -v to get more diff
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migration_processed_expiry.py::test_taking_a_marker_off_brings_back_the_upload_it_hid
============================== 1 failed in 0.69s ===============================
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

voc-datalake/lambda/shared/test/test_migration_processed_expiry.py .     [100%]

============================== 1 passed in 0.61s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migration_processed_expiry.py .     [100%]

============================== 1 passed in 0.63s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migration_processed_expiry.py .     [100%]

============================== 1 passed in 0.62s ===============================
```

## Reasons

`test_taking_a_marker_off_brings_back_the_upload_it_hid`: as its name says. Real path: the expiry's own pieces (scripts/workspaces/migration_processed_expiry.py) and the command's settle (scripts/workspaces/expire_processed.py) over moto's bucket and tables, or over the test's recording store where it says; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (3 red in the run). Green 3/3 after the restore; no clock or sleep. Its breaks written here, at the frozen sha, one per rule (a fix whose tests drive its new store).
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
