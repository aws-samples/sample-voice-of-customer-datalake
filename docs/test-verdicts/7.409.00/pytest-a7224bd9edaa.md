---
item: 7.409.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py::test_a_legacy_prototype_known_by_its_sort_key_has_its_page_copied
digest: c5df5f1f4b1be568b6f18ebea32ea51868d862a3d85e749bec824bad11b4cc01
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

3h-M2's copy of the projects' objects (the voc-projects wave, P2): each object a project's rows name is copied under default's ws/{d}/ prefix before the row, and the row rewritten to name the copy, e…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py::test_a_legacy_prototype_known_by_its_sort_key_has_its_page_copied
```

## Break

In `voc-datalake/scripts/workspaces/migration_row_objects.py`, `typed = item.get('document_type') == PROTOTYPE_TYPE or str(item.get('sk', '')).startswith(PROTOTYPE_SK_PREFIX)` became `typed = item.get('document_type') == PROTOTYPE_TYPE  # voc-eval3 break`. In my scratch tree at train 18's frozen sha (a2c912d05) with the staged landing fix's nine files copied in from voc-mp-work's index (the tree above, 80f07eda); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_row_objects.py b/voc-datalake/scripts/workspaces/migration_row_objects.py
index fc5fc1b62..7de899f14 100644
--- a/voc-datalake/scripts/workspaces/migration_row_objects.py
+++ b/voc-datalake/scripts/workspaces/migration_row_objects.py
@@ -132,7 +132,7 @@ def is_prototype(item: Mapping[str, Any], pk: object | None = None) -> bool:
     bookkeeping rows in its versions partition (its counter, allocations, legacy assignments) carry the same type and
     are none. ``pk``: the source partition when ``item`` is a copy (its own ``pk`` is default's)."""
     partition = item.get('pk') if pk is None else pk
-    typed = item.get('document_type') == PROTOTYPE_TYPE or str(item.get('sk', '')).startswith(PROTOTYPE_SK_PREFIX)
+    typed = item.get('document_type') == PROTOTYPE_TYPE  # voc-eval3 break
     return typed and _project_of_pk(partition) is not None
 
 
```

## Red

The test file run on this break; its section, red at its own assertion:

```
______ test_a_legacy_prototype_known_by_its_sort_key_has_its_page_copied _______
voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py:402: in test_a_legacy_prototype_known_by_its_sort_key_has_its_page_copied
    assert report['families']['projects']['objects_copied'] == 5
E   assert 4 == 5

FAILED voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py::test_a_legacy_prototype_known_by_its_sort_key_has_its_page_copied
======================== 1 failed, 164 passed in 30.17s ========================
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

============================== 1 passed in 1.47s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py .   [100%]

============================== 1 passed in 1.17s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py .   [100%]

============================== 1 passed in 1.05s ===============================
```

## Reasons

Legacy rows carry no ``document_type``: the app reads a ``PROTOTYPE#`` row as a prototype (shared/document_versions.py ``managed_document_type``), so its page is copied too. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's rebuilt commit and its carries (voc-eval3's lines in voc-lead.md, 12-06 14:35 to 12-07 06:59) and run again here.
