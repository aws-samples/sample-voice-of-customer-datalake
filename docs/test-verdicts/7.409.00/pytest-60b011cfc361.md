---
item: 7.409.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py::test_a_held_hold_is_renewed_before_each_write_and_after_each_object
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py::test_a_held_hold_is_renewed_before_each_write_and_after_each_object
```

## Break

In `voc-datalake/scripts/workspaces/migrate_copy.py` `_move_objects`, the hold's renewal after each object dropped (`renew()` after `_count_object(...)` removed), so the last renewal before the page's rows never happens. In my scratch tree at train 20's frozen sha (23b785e67) with the two staged landing fixes' files copied in from voc-mp-work's index (the tree above, a3dcd59f); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
index c913abddf..c22379ba5 100644
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -1996,7 +1996,6 @@ def _move_objects(store: Store, ws: str, moves: Sequence[row_objects.Move], key:
     (``migration_lock``), its rows unwritten and every copy so far reachable by the prefix sweep."""
     for move in dict.fromkeys(moves):
         _count_object(counts, *store.copy_row_object(ws, move, key, renew))
-        renew()
 
 
 def _count_object(counts: copier.Counts, outcome: str, digest: str) -> None:
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_____ test_a_held_hold_is_renewed_before_each_write_and_after_each_object ______
voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py:493: in test_a_held_hold_is_renewed_before_each_write_and_after_each_object
    assert asked == [HOLDER] * 8  # one before each of the four writes and one after each object, the last before rows
    ^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   AssertionError: assert ['migration-m...on-m2-obj123'] == ['migration-m...-obj123', ...]
E     
E     Right contains 4 more items, first extra item: 'migration-m2-obj123'
E     Use -v to get more diff

FAILED voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py::test_a_held_hold_is_renewed_before_each_write_and_after_each_object
======================== 4 failed, 67 passed in 20.10s =========================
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

voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py .   [100%]

============================== 1 passed in 0.87s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py .   [100%]

============================== 1 passed in 0.85s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py .   [100%]

============================== 1 passed in 0.90s ===============================
```

## Reasons

The hold is renewed before each object's write (the engine's ``renew``) and after each object, written or found already, so the last renewal comes before the page's rows: a hold lost there stops the page with its rows unwritten. 7.421.00 renamed this test from ``..._and_once_more_before_the_rows`` and moved the renewal into the loop; voc-lead registered the new name in place of the old entry (train 20). Real path: the migration's own script over moto, the hold counted through the store's renewal, nothing of the rule under test mocked. Not a tautology: the expected renewals are the test's own count over its fixture's objects. Red on this break at its own assertion. Green 3/3 after the restore; no clock or sleep.
