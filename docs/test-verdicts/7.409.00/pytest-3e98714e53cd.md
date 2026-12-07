---
item: 7.409.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py::test_a_product_documents_key_not_its_own_refuses[another-documents]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py::test_a_product_documents_key_not_its_own_refuses[another-documents]'
```

## Break

In `voc-datalake/scripts/workspaces/migration_row_objects.py`, `return key in (product_doc_raw_key(project, document, ext, workspace=None),  # deployment: the source's keys` became `return key.startswith(product_doc_raw_key(project, document, ext, workspace=None).rsplit('/', 1)[0] + '/') or key in (  # voc-eval3 break: any document's raw key`. In my scratch tree at train 18's frozen sha (a2c912d05) with the staged landing fix's nine files copied in from voc-mp-work's index (the tree above, 80f07eda); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_row_objects.py b/voc-datalake/scripts/workspaces/migration_row_objects.py
index fc5fc1b62..93b203b06 100644
--- a/voc-datalake/scripts/workspaces/migration_row_objects.py
+++ b/voc-datalake/scripts/workspaces/migration_row_objects.py
@@ -190,7 +190,7 @@ def _own_document_key(item: Mapping[str, Any], project: str, name: str, key: str
     stem, _, ext = key.rpartition('.')
     if not ext or not ext.isalnum() or not stem:
         return False
-    return key in (product_doc_raw_key(project, document, ext, workspace=None),  # deployment: the source's keys
+    return key.startswith(product_doc_raw_key(project, document, ext, workspace=None).rsplit('/', 1)[0] + '/') or key in (  # voc-eval3 break: any document's raw key
                    product_doc_source_key(project, document, ext, workspace=None))  # deployment: the source's keys
 
 
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_____ test_a_product_documents_key_not_its_own_refuses[another-documents] ______
voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py:442: in test_a_product_documents_key_not_its_own_refuses
    assert (report['status'], report['reason']) == ('refused', 'object_elsewhere')
                              ^^^^^^^^^^^^^^^^
E   KeyError: 'reason'

FAILED voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py::test_a_product_documents_key_not_its_own_refuses[another-documents]
========================= 1 failed, 5 passed in 1.63s ==========================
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

============================== 1 passed in 0.77s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py .   [100%]

============================== 1 passed in 0.71s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py .   [100%]

============================== 1 passed in 0.70s ===============================
```

## Reasons

The readers build a document's keys from its ids (shared/product_sources.py): a stored key naming any other object is one they never ask for, refused rather than copied. This case: `another-documents`. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's rebuilt commit and its carries (voc-eval3's lines in voc-lead.md, 12-06 14:35 to 12-07 06:59) and run again here.
