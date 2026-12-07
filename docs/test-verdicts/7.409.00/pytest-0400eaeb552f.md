---
item: 7.409.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py::test_the_rows_name_the_copies_and_the_deployments_stay_as_they_are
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py::test_the_rows_name_the_copies_and_the_deployments_stay_as_they_are
```

## Break

In `voc-datalake/scripts/workspaces/migration_row_objects.py`, `changed[name] = _ws_key(ws, key)` became `pass  # voc-eval3 break`. In my scratch tree at train 18's frozen sha (a2c912d05) with the staged landing fix's nine files copied in from voc-mp-work's index (the tree above, 80f07eda); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_row_objects.py b/voc-datalake/scripts/workspaces/migration_row_objects.py
index fc5fc1b62..5eec40270 100644
--- a/voc-datalake/scripts/workspaces/migration_row_objects.py
+++ b/voc-datalake/scripts/workspaces/migration_row_objects.py
@@ -252,7 +252,7 @@ def rewritten(item: dict[str, Any]) -> dict[str, Any]:
     for name in DOCUMENT_KEY_ATTRIBUTES:
         key = item.get(name)
         if isinstance(key, str) and key:
-            changed[name] = _ws_key(ws, key)
+            pass  # voc-eval3 break
     for name in dropped_attributes(item, source_pk):
         changed.pop(name, None)
     if has_page(item, source_pk) and item.get(PROTOTYPE_URL) and item.get(PROTOTYPE_FORMAT) != HTML_FORMAT:
```

## Red

The test file run on this break; its section, red at its own assertion:

```
______ test_the_rows_name_the_copies_and_the_deployments_stay_as_they_are ______
voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py:119: in test_the_rows_name_the_copies_and_the_deployments_stay_as_they_are
    assert (document['s3_raw_key'], document['s3_extracted_key']) == (f'ws/{ws}/{RAW}', f'ws/{ws}/{EXTRACTED}')
E   AssertionError: assert ('projects/pr...ed/doc_1.txt') == ('ws/ws_01M98...ed/doc_1.txt')
E     
E     At index 0 diff: 'projects/proj_1/product_docs/raw/doc_1.md' != 'ws/ws_01M9860296DX64GFTZPRG9JCXD/projects/proj_1/product_docs/raw/doc_1.md'
E     Use -v to get more diff

FAILED voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py::test_the_rows_name_the_copies_and_the_deployments_stay_as_they_are
======================== 2 failed, 163 passed in 38.09s ========================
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

============================== 1 passed in 0.92s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py .   [100%]

============================== 1 passed in 0.92s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py .   [100%]

============================== 1 passed in 0.96s ===============================
```

## Reasons

`test_the_rows_name_the_copies_and_the_deployments_stay_as_they_are`: as its name says. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's rebuilt commit and its carries (voc-eval3's lines in voc-lead.md, 12-06 14:35 to 12-07 06:59) and run again here.
