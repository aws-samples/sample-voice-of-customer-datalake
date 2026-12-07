---
item: 7.409.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py::test_a_changed_copys_digest_is_of_the_copy_default_holds_and_its_part_counted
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py::test_a_changed_copys_digest_is_of_the_copy_default_holds_and_its_part_counted
```

## Break

In `voc-datalake/scripts/workspaces/migration_objects.py`, `return Copied(CHANGED, there_sha, there_headers)` became `return Copied(CHANGED, source_sha, header_sha)  # voc-eval3 break`. In my scratch tree at train 18's frozen sha (a2c912d05) with the staged landing fix's nine files copied in from voc-mp-work's index (the tree above, 80f07eda); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_objects.py b/voc-datalake/scripts/workspaces/migration_objects.py
index 75b42473a..96d1ce9be 100644
--- a/voc-datalake/scripts/workspaces/migration_objects.py
+++ b/voc-datalake/scripts/workspaces/migration_objects.py
@@ -456,7 +456,7 @@ def _compared(s3: Any, bucket: str, target: str, family: str, source_sha: str, h
     if there_sha != source_sha or there_headers != header_sha:
         if not changed_ok:
             raise ObjectDiffers(family)
-        return Copied(CHANGED, there_sha, there_headers)
+        return Copied(CHANGED, source_sha, header_sha)  # voc-eval3 break
     return Copied(ALREADY, there_sha, header_sha)
 
 
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_ test_a_changed_copys_digest_is_of_the_copy_default_holds_and_its_part_counted _
voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py:519: in test_a_changed_copys_digest_is_of_the_copy_default_holds_and_its_part_counted
    assert _expected_digest(deployment, target) in _parts(deployment, 'objects')  # under the run's own data key
    ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   AssertionError: assert '741bea81f29fbca4033127f0f4bf5d923502051b0967cf90c9625dda36ed2bed' in ['35b0460011bf795adbc61cec3ce830eb56c84b5d78999ef30985bd4ea6731a3f', '7404395ed6c325b0a1696202db1d286aba9d0a7c7dc017fa...9ac6f048df1a54315a940370118b9eab806b5c6db71c76514', '6c9c22f417c3c7d6ba66143861cd5e22ded36fdca8864faa5d7bf97ed7272963']
E    +  where '741bea81f29fbca4033127f0f4bf5d923502051b0967cf90c9625dda36ed2bed' = _expected_digest(namespace(store=Store(default_holder=<function store_for.<locals>.<lambda> at 0xf0205281b110>, meta=<function store_fo...cript=<module 'migrate_copy' from '<scratch>/voc-datalake/scripts/workspaces/migrate_copy.py'>), 'ws/ws_01M9860E3JX8448YNQXZCENH85/projects/proj_1/product_docs/raw/doc_1.md')
E    +  and   ['35b0460011bf795adbc61cec3ce830eb56c84b5d78999ef30985bd4ea6731a3f', '7404395ed6c325b0a1696202db1d286aba9d0a7c7dc017fa...9ac6f048df1a54315a940370118b9eab806b5c6db71c76514', '6c9c22f417c3c7d6ba66143861cd5e22ded36fdca8864faa5d7bf97ed7272963'] = _parts(namespace(store=Store(default_holder=<function store_for.<locals>.<lambda> at 0xf0205281b110>, meta=<function store_fo...cript=<module 'migrate_copy' from '<scratch>/voc-datalake/scripts/workspaces/migrate_copy.py'>), 'objects')

FAILED voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py::test_a_changed_copys_digest_is_of_the_copy_default_holds_and_its_part_counted
======================== 1 failed, 164 passed in 30.30s ========================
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

============================== 1 passed in 1.04s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py .   [100%]

============================== 1 passed in 1.09s ===============================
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

The page records what default holds, as the engine digests a changed row's (``copy_page``): M3's verify reading default back finds it equal, the delta finds the source's differing. Each part record counts its own digests. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's rebuilt commit and its carries (voc-eval3's lines in voc-lead.md, 12-06 14:35 to 12-07 06:59) and run again here.
