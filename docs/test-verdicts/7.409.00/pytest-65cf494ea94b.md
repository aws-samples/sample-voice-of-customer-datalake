---
item: 7.409.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py::test_a_hold_lost_before_an_objects_write_stops_the_page_before_its_rows
digest: 367ab5abfa8b92c2dc677d1ef91f9d1ac4107e2c49b512726906ede02c6fc59b
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-c/author
sha: 23b785e6769b320091ec979e1a95432daaa30db8
tree: a3dcd59f8fc127c7b397bccfd5841dc86d4ffbf6
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M2's copy of the projects' objects (the voc-projects wave, P2): each object a project's rows name is copied under default's ws/{d}/ prefix before the row, and the row rewritten to name the copy, e…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py::test_a_hold_lost_before_an_objects_write_stops_the_page_before_its_rows
```

## Break

In `voc-datalake/scripts/workspaces/migrate_copy.py`, `_move_objects(store, ws, moves.get(name, ()), key, families[name], renew); # Listed first, as the stores do: no copied row default's hard delete cannot find (M2 #4, #5, #6).` became `_move_objects(store, ws, moves.get(name, ()), key, families[name], renew)  # voc-eval3 break: after the rows`. In my scratch tree at train 18's frozen sha (a2c912d05) with the staged landing fix's nine files copied in from voc-mp-work's index (the tree above, 80f07eda); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
index af9384bfa..c760734a3 100644
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -1943,9 +1943,7 @@ def _copy_one_page(store: Store, step: str, ws: str, key: bytes, families: Mappi
     for name, rows in by_family.items():
         # The objects first (P2, P4: each reached by default's prefix sweep, rows or not), so every row put after, a
         # registered item row too, names a copy that is there.
-        _move_objects(store, ws, moves.get(name, ()), key, families[name], renew)
         _register_before(store, ws, at, rows, families[name], registered, links, library)
-        # Listed first, as the stores do: no copied row default's hard delete cannot find (M2 #4, #5, #6).
         listed_in = copier.listing_table(table, name)
         copier.list_page(rows, table, name, ws, at, families[name],
                          put_new=lambda item, listed_in=listed_in: store.put_copy(listed_in, item))
@@ -1953,6 +1951,7 @@ def _copy_one_page(store: Store, step: str, ws: str, key: bytes, families: Mappi
                          put_new=lambda item: store.put_copy(table, item),
                          existing=lambda item: store.read_copy(table, item),
                          **({'transform': transforms[name]} if name in transforms else {}))
+        _move_objects(store, ws, moves.get(name, ()), key, families[name], renew)  # voc-eval3 break: after the rows
     if copied_now:
         renew()  # and still this run's before the checkpoint
     store.put_checkpoint(
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
___ test_a_hold_lost_before_an_objects_write_stops_the_page_before_its_rows ____
voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py:482: in test_a_hold_lost_before_an_objects_write_stops_the_page_before_its_rows
    assert not any(sk.startswith(('PERSONA#', 'PRODUCT_DOC#', 'PROTOTYPE#'))
E   assert not True
E    +  where True = any(<generator object test_a_hold_lost_before_an_objects_write_stops_the_page_before_its_rows.<locals>.<genexpr> at 0xe1ffaf767c40>)
---------------------------- Captured stdout setup -----------------------------
{"level":"INFO","location":"create_default:191","message":"Default created for the migration","timestamp":"2026-12-07 12:00:00,591+0000","service":"test-shared","workspace_id":"ws_01M986022BFTMDMQ918S864HK2"}
------------------------------ Captured log setup ------------------------------
INFO     test-shared:platform_workspaces.py:191 Default created for the migration
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py::test_a_hold_lost_before_an_objects_write_stops_the_page_before_its_rows
============================== 1 failed in 0.87s ===============================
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

voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py .   [100%]

============================== 1 passed in 0.83s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py .   [100%]

============================== 1 passed in 0.78s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py .   [100%]

============================== 1 passed in 0.76s ===============================
```

## Reasons

The hold is renewed before each object's write (the engine's ``renew``): a hold lost stops the page there, nothing more written, its rows unwritten (every copy so far under default's prefix, which the hard delete sweeps). Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (5 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's rebuilt commit and its carries (voc-eval3's lines in voc-lead.md, 12-06 14:35 to 12-07 06:59) and run again here.
- **Re-recorded** by voc-eval3/1: train 20's frozen sha (23b785e67) with its two staged landing fixes (tree a3dcd59f): the entry moved with 7.421.00's and the fixes' edits; the verdict's own multi-hunk break applied again by its hunks' exact context (their line numbers moved) The Break above is the recorded one, replayed; the Red and Green above are this run's.
