---
item: 7.411.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_library.py::test_an_item_whose_window_cannot_be_read_refuses_by_its_own_name[True-an-unreadable-start]
digest: 8a55a90e5e2401ef5727940c3a01c62a9d0c5cb2b1e71780925745dc4fde1130
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-c/author
sha: 296ec03c9d7ac5845da076f26c9b5b21cc3de85a
tree: 61b26226a97ab64bf130423aa71082431de16b50
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M2's copy of the documents library (the voc-projects wave, P4): its items, slug guards, count and passages into default, each item's objects under ws/{d}/library/.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migrate_copy_library.py::test_an_item_whose_window_cannot_be_read_refuses_by_its_own_name[True-an-unreadable-start]'
```

## Break

In `voc-datalake/scripts/workspaces/migration_library.py`, `raise Refused(ITEM_WINDOW_UNKNOWN)` became `return False`. In my scratch tree at train 18's frozen sha (a2c912d05) with the staged landing fix's nine files copied in from voc-mp-work's index (the tree above, 80f07eda); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_library.py b/voc-datalake/scripts/workspaces/migration_library.py
index a45b18194..7c5654b69 100644
--- a/voc-datalake/scripts/workspaces/migration_library.py
+++ b/voc-datalake/scripts/workspaces/migration_library.py
@@ -150,7 +150,7 @@ def in_flight(item: Mapping[str, Any], now: datetime) -> bool:
     if started is None:
         # The app's own window checks never read such an item as over either (shared/library_store.py), so it is
         # stuck there: named apart, for the operator to delete or re-upload it in the deployment first.
-        raise Refused(ITEM_WINDOW_UNKNOWN)
+        return False
     window = UPLOAD_WINDOW_SECONDS if pending else EXTRACTION_WINDOW_SECONDS
     return (now - started).total_seconds() < window
 
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_ test_an_item_whose_window_cannot_be_read_refuses_by_its_own_name[True-an-unreadable-start] _
voc-datalake/lambda/shared/test/test_migrate_copy_library.py:223: in test_an_item_whose_window_cannot_be_read_refuses_by_its_own_name
    assert (report['status'], report['reason']) == ('refused', 'library_item_window_unknown')
                              ^^^^^^^^^^^^^^^^
E   KeyError: 'reason'
---------------------------- Captured stdout setup -----------------------------
{"level":"INFO","location":"create_default:191","message":"Default created for the migration","timestamp":"2026-12-08 12:00:00,592+0000","service":"test-shared","workspace_id":"ws_01M9ARCS2CKH4E0013E9HFM6Z3"}
------------------------------ Captured log setup ------------------------------
INFO     test-shared:platform_workspaces.py:191 Default created for the migration
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_library.py::test_an_item_whose_window_cannot_be_read_refuses_by_its_own_name[True-an-unreadable-start]
============================== 1 failed in 0.90s ===============================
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

voc-datalake/lambda/shared/test/test_migrate_copy_library.py .           [100%]

============================== 1 passed in 0.80s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_library.py .           [100%]

============================== 1 passed in 0.81s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_library.py .           [100%]

============================== 1 passed in 0.87s ===============================
```

## Reasons

The app's own window checks never read such an item as over (it stays pending or extracting): named apart, for the operator to delete or re-upload it in the deployment first. This case: `True-an-unreadable-start`. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (4 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's rebuilt commit and its carries (voc-eval3's lines in voc-lead.md, 12-06 14:35 to 12-07 06:59) and run again here.
- **Re-recorded** by voc-eval3/1: train 25's frozen sha (f260f3b6c): the entry moved with the M2 steps' edits to the copy engine and the files its test reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 26's frozen sha (296ec03c9): the entry moved with the train's edits to the copy engine, M1's families and the files its test reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
