---
item: 7.485.01
test: voc-datalake/lambda/shared/test/test_migration_processed_expiry.py::test_a_records_own_marker_with_no_data_left_under_it_confirms_the_delete
digest: 1eb592b3cc4d9efde17cd8ae2808b94734c5259d4762f9f0da6126e18caac4d8
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-h
sha: 07e3d7e4e7f261809d503767955457a370dd4239
tree: 5f4804ab825faa83421cbbd97a6b4482f40a01e1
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_processed_expiry.py::test_a_records_own_marker_with_no_data_left_under_it_confirms_the_delete
```

## Break

In `voc-datalake/scripts/workspaces/migration_processed_expiry.py`, `return (DELETED, False) if marker and marker in found.markers else (NOT_CURRENT, False)` became `return (NOT_CURRENT, False)  # voc-eval3 break`. In my scratch tree at train 32's frozen sha (07e3d7e4e) with the landing fixes staged (tree 5f4804ab, the staged files copied in and checked equal to the index); restored and checked byte for byte. Taken for voc-eval (the Mac's 04:22).

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_processed_expiry.py b/voc-datalake/scripts/workspaces/migration_processed_expiry.py
--- a/voc-datalake/scripts/workspaces/migration_processed_expiry.py
+++ b/voc-datalake/scripts/workspaces/migration_processed_expiry.py
@@ -262,7 +262,7 @@
     if found is None:
         return NOT_CURRENT, False
     if not found.versions:
-        return (DELETED, False) if marker and marker in found.markers else (NOT_CURRENT, False)
+        return (NOT_CURRENT, False)  # voc-eval3 break
     later = version_read in found.versions and found.versions.index(version_read) > 0
     own_gone = bool(marker) and marker not in found.markers
     if not found.latest_is_marker:
```

## Red

The test file run on this break; its section, red at its own assertion:

```
___ test_a_records_own_marker_with_no_data_left_under_it_confirms_the_delete ___
voc-datalake/lambda/shared/test/test_migration_processed_expiry.py:352: in test_a_records_own_marker_with_no_data_left_under_it_confirms_the_delete
    assert expiry.settled('v1', 'm1', _history(expiry, 'm1', True, ())) == ('deleted', False)
E   AssertionError: assert ('not_current', False) == ('deleted', False)
E     
E     At index 0 diff: 'not_current' != 'deleted'
E     Use -v to get more diff

FAILED voc-datalake/lambda/shared/test/test_migration_processed_expiry.py::test_a_records_own_marker_with_no_data_left_under_it_confirms_the_delete
========================= 1 failed, 95 passed in 3.94s =========================
```

## Green

Three runs of the command above after restoring the file (`cmp` equal to the evaluated copy), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migration_processed_expiry.py .     [100%]

============================== 1 passed in 0.48s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migration_processed_expiry.py .     [100%]

============================== 1 passed in 0.93s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migration_processed_expiry.py .     [100%]

============================== 1 passed in 0.57s ===============================
```

## Reasons

The version read aged out under the record's own marker (its 7 noncurrent days): the delete took. Real path: the expiry's own pieces (scripts/workspaces/migration_processed_expiry.py) and the command's settle (scripts/workspaces/expire_processed.py) over moto's bucket and tables, or over the test's recording store where it says; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Its breaks written here, at the frozen sha, one per rule (a fix whose tests drive its new store).
