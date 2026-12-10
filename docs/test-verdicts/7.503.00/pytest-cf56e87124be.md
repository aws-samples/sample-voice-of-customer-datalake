---
item: 7.503.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_page_check.py::test_the_stop_is_a_not_found_error_so_a_one_hold_step_names_it_as_before
digest: 9760850cc53d15090ea73c0af6409306269e75af2e5acf2ee821306efb07f30b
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

3h-M2/M3: each page of a walk reads default's META again under its hold (voc-eval2's 03:15 observation on 7.501.00).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_page_check.py::test_the_stop_is_a_not_found_error_so_a_one_hold_step_names_it_as_before
```

## Break

In `voc-datalake/scripts/workspaces/migrate_copy.py`, `class DefaultNotMigrating(NotFoundError):` became `class DefaultNotMigrating(RuntimeError):  # voc-eval3 break`. In my scratch tree at train 34's frozen sha (740b2ee67, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -631,7 +631,7 @@
     return found if refused is None else refused
 
 
-class DefaultNotMigrating(NotFoundError):
+class DefaultNotMigrating(RuntimeError):  # voc-eval3 break
     """Default is no longer the migration's ``migrating`` workspace (``_still_migrating``). A NotFoundError, so
     ``_held_or_stopped`` names it as before (it reads every NotFoundError so: the delta-gone walks, the member pass,
     the plugins and the credentials); the row and object walks catch this one alone, so there a missing item never
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
___ test_the_stop_is_a_not_found_error_so_a_one_hold_step_names_it_as_before ___
voc-datalake/lambda/shared/test/test_migrate_copy_page_check.py:115: in test_the_stop_is_a_not_found_error_so_a_one_hold_step_names_it_as_before
    assert issubclass(script.DefaultNotMigrating, NotFoundError)
E   AssertionError: assert False
E    +  where False = issubclass(<class 'migrate_copy.DefaultNotMigrating'>, NotFoundError)
E    +    where <class 'migrate_copy.DefaultNotMigrating'> = <module 'migrate_copy' from '<scratch>/voc-datalake/scripts/workspaces/migrate_copy.py'>.DefaultNotMigrating
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_page_check.py::test_the_stop_is_a_not_found_error_so_a_one_hold_step_names_it_as_before
============================== 1 failed in 0.45s ===============================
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

voc-datalake/lambda/shared/test/test_migrate_copy_page_check.py .        [100%]

============================== 1 passed in 0.42s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_page_check.py .        [100%]

============================== 1 passed in 0.39s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_page_check.py .        [100%]

============================== 1 passed in 0.39s ===============================
```

## Reasons

`test_the_stop_is_a_not_found_error_so_a_one_hold_step_names_it_as_before`: as its name says. Real path: M2's and M3's walks (scripts/workspaces/migrate_copy.py, rows, objects and delta-gone) over moto's tables and bucket; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (5 red in the run). Green 3/3 after the restore; no clock or sleep. Judged as plumbing: each test red on an isolating break of the per-page check it holds; written here, at the frozen sha.
- **Re-recorded** by voc-eval3/1: Moved at train 38's freeze (ecf475a6b, voc-lead's CodeQL fix staged: tree 4bba21ee): train 38's test changes (7.520.00's among them) moved the digest; the test and its Break unchanged. The Break above is the recorded one, replayed; the Red and Green above are this run's.
