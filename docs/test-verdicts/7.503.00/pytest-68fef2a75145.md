---
item: 7.503.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_page_check.py::test_a_missing_item_in_a_page_is_never_read_as_default_not_migrating
digest: 90a17520399bbd5e5094100f669a1551c5068cdca3ab9353929ae23ca352c23f
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-h
sha: 740b2ee67d10e00388c7fb8af9e69e862619880e
tree: 1b6b4f4fa64ff5445b17c40386d4edb929c7b4f9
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_page_check.py::test_a_missing_item_in_a_page_is_never_read_as_default_not_migrating
```

## Break

In `voc-datalake/scripts/workspaces/migrate_copy.py`, `except DefaultNotMigrating:  # opened or deleted since the last page` became `except NotFoundError:  # voc-eval3 break`. In my scratch tree at train 34's frozen sha (740b2ee67, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -2451,7 +2451,7 @@
                 _copy_one_page, store, step, ws, key, families, cursor, pages + 1, now, guard, holder, inline), lock)
         except PageLockHeld as yielded:  # an erasure waits or holds the lock: a rerun resumes from the checkpoint
             return stopped_at(reason=yielded.reason, **shown_inline())
-        except DefaultNotMigrating:  # opened or deleted since the last page
+        except NotFoundError:  # voc-eval3 break
             return stopped_at(reason=DEFAULT_NOT_MIGRATING, **shown_inline())
         except _PAGE_STOPS as stopped:  # each named (``_stopped_fields``); a rerun redoes the page
             return stopped_at(**_stopped_fields(stopped), **shown_inline())
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_____ test_a_missing_item_in_a_page_is_never_read_as_default_not_migrating _____
voc-datalake/lambda/shared/test/test_migrate_copy_page_check.py:109: in test_a_missing_item_in_a_page_is_never_read_as_default_not_migrating
    with pytest.raises(NotFoundError) as raised:
         ^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   Failed: DID NOT RAISE NotFoundError

FAILED voc-datalake/lambda/shared/test/test_migrate_copy_page_check.py::test_a_missing_item_in_a_page_is_never_read_as_default_not_migrating
========================= 1 failed, 11 passed in 3.93s =========================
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

voc-datalake/lambda/shared/test/test_migrate_copy_page_check.py .        [100%]

============================== 1 passed in 0.72s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_page_check.py .        [100%]

============================== 1 passed in 0.73s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_page_check.py .        [100%]

============================== 1 passed in 0.75s ===============================
```

## Reasons

`test_a_missing_item_in_a_page_is_never_read_as_default_not_migrating`: as its name says. Real path: M2's and M3's walks (scripts/workspaces/migrate_copy.py, rows, objects and delta-gone) over moto's tables and bucket; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Judged as plumbing: each test red on an isolating break of the per-page check it holds; written here, at the frozen sha.
