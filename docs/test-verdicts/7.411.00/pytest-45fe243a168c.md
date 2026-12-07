---
item: 7.411.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_library.py::test_each_item_row_and_its_objects_go_in_before_its_passages
digest: 4c6685635eb681d56e814420f61be3f421d1f92933280ddc53b36f87e81ca767
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-c/author
sha: a2c912d0554c7f5fe37f77345fa5c3a9979cb2fa
tree: 80f07eda920e787a1b18f19533501e48bfb1c330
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_library.py::test_each_item_row_and_its_objects_go_in_before_its_passages
```

## Break

In `voc-datalake/scripts/workspaces/migrate_copy.py`, `_move_objects(store, ws, moves.get(name, ()), key, families[name], renew)` became `_move_objects(store, ws, moves.get(name, ()), key, families[name], renew)  # voc-eval3 break: after the registry rows`. In my scratch tree at train 18's frozen sha (a2c912d05) with the staged landing fix's nine files copied in from voc-mp-work's index (the tree above, 80f07eda); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
index af9384bfa..3affa6be4 100644
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -1943,8 +1943,8 @@ def _copy_one_page(store: Store, step: str, ws: str, key: bytes, families: Mappi
     for name, rows in by_family.items():
         # The objects first (P2, P4: each reached by default's prefix sweep, rows or not), so every row put after, a
         # registered item row too, names a copy that is there.
-        _move_objects(store, ws, moves.get(name, ()), key, families[name], renew)
         _register_before(store, ws, at, rows, families[name], registered, links, library)
+        _move_objects(store, ws, moves.get(name, ()), key, families[name], renew)  # voc-eval3 break: after the registry rows
         # Listed first, as the stores do: no copied row default's hard delete cannot find (M2 #4, #5, #6).
         listed_in = copier.listing_table(table, name)
         copier.list_page(rows, table, name, ws, at, families[name],
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_________ test_each_item_row_and_its_objects_go_in_before_its_passages _________
voc-datalake/lambda/shared/test/test_migrate_copy_library.py:151: in test_each_item_row_and_its_objects_go_in_before_its_passages
    assert order[:3] == [f'object {ORIGINAL}', f'object {EXTRACTED}', f'row ITEM#{ITEM}']
E   AssertionError: assert ['row ITEM#li...3d/extracted'] == ['object libr...000_0a1b2c3d']
E     
E     At index 0 diff: 'row ITEM#lib_20250102090000_0a1b2c3d' != 'object library/lib_20250102090000_0a1b2c3d/original'
E     Use -v to get more diff

FAILED voc-datalake/lambda/shared/test/test_migrate_copy_library.py::test_each_item_row_and_its_objects_go_in_before_its_passages
=================== 1 failed, 702 passed in 64.12s (0:01:04) ===================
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

voc-datalake/lambda/shared/test/test_migrate_copy_library.py .           [100%]

============================== 1 passed in 0.78s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_library.py .           [100%]

============================== 1 passed in 0.79s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_library.py .           [100%]

============================== 1 passed in 0.82s ===============================
```

## Reasons

The passages met first, one a page: the item row is put with the first of them and its two objects before it, each object once in the run though the item's rows span four pages. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's rebuilt commit and its carries (voc-eval3's lines in voc-lead.md, 12-06 14:35 to 12-07 06:59) and run again here.
