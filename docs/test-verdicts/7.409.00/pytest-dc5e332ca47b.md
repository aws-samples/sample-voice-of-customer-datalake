---
item: 7.409.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py::test_every_copy_is_under_defaults_prefix_and_a_draft_is_not_copied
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py::test_every_copy_is_under_defaults_prefix_and_a_draft_is_not_copied
```

## Break

In `voc-datalake/scripts/workspaces/migration_row_objects.py`, `return f'ws/{ws}/{key}'` became `return key  # voc-eval3 break`. In my scratch tree at train 18's frozen sha (a2c912d05) with the staged landing fix's nine files copied in from voc-mp-work's index (the tree above, 80f07eda); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_row_objects.py b/voc-datalake/scripts/workspaces/migration_row_objects.py
index fc5fc1b62..896b06367 100644
--- a/voc-datalake/scripts/workspaces/migration_row_objects.py
+++ b/voc-datalake/scripts/workspaces/migration_row_objects.py
@@ -109,7 +109,7 @@ class Move:
 
 
 def _ws_key(ws: str, key: str) -> str:
-    return f'ws/{ws}/{key}'
+    return key  # voc-eval3 break
 
 
 def _project_of_pk(pk: object) -> str | None:
```

## Red

The test file run on this break; its section, red at its own assertion:

```
______ test_every_copy_is_under_defaults_prefix_and_a_draft_is_not_copied ______
voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py:133: in test_every_copy_is_under_defaults_prefix_and_a_draft_is_not_copied
    assert made == {f'ws/{deployment.ws}/{key}' for key in OBJECTS}
E   AssertionError: assert set() == {'ws/ws_01M98...1/doc_2.html'}
E     
E     Extra items in the right set:
E     'ws/ws_01M98602GSN59WQTQCHG5C7VW1/avatars/per_1/0123456789abcdef01234567.jpeg'
E     'ws/ws_01M98602GSN59WQTQCHG5C7VW1/prototypes/proj_1/doc_2.html'
E     'ws/ws_01M98602GSN59WQTQCHG5C7VW1/projects/proj_1/product_docs/extracted/doc_1.txt'
E     'ws/ws_01M98602GSN59WQTQCHG5C7VW1/projects/proj_1/product_docs/raw/doc_1.md'
E     Use -v to get more diff

FAILED voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py::test_every_copy_is_under_defaults_prefix_and_a_draft_is_not_copied
======================= 25 failed, 140 passed in 30.50s ========================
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

============================== 1 passed in 0.88s ===============================
```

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

============================== 1 passed in 0.90s ===============================
```

## Reasons

Default's hard delete sweeps ``ws/{d}/`` whole: every copy is there, reached with or without its row. A draft's page is named only by voc-jobs' job rows, never copied. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (25 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's rebuilt commit and its carries (voc-eval3's lines in voc-lead.md, 12-06 14:35 to 12-07 06:59) and run again here.
