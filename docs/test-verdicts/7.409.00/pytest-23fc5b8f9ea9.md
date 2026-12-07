---
item: 7.409.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py::test_a_typed_avatar_url_names_no_object_and_is_copied_as_it_is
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py::test_a_typed_avatar_url_names_no_object_and_is_copied_as_it_is
```

## Break

In `voc-datalake/scripts/workspaces/migration_row_objects.py`, `if uri is None or uri == '' or (isinstance(uri, str) and not uri.startswith(S3_URI_PREFIX)):` became `if uri is None or uri == '':  # voc-eval3 break`. In my scratch tree at train 18's frozen sha (a2c912d05) with the staged landing fix's nine files copied in from voc-mp-work's index (the tree above, 80f07eda); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_row_objects.py b/voc-datalake/scripts/workspaces/migration_row_objects.py
index fc5fc1b62..b4ed59c3e 100644
--- a/voc-datalake/scripts/workspaces/migration_row_objects.py
+++ b/voc-datalake/scripts/workspaces/migration_row_objects.py
@@ -198,7 +198,7 @@ def _avatar_key(uri: object, bucket: str) -> str | None:
     """The key of an avatar URI in the raw bucket; None for no avatar, or for one that names no object of the
     bucket's (a URL someone typed: the readers answer any non-``s3://`` value as none, so it is copied as it is);
     Refused (``object_elsewhere``) for any other value (another bucket, another prefix, a key that is not plain)."""
-    if uri is None or uri == '' or (isinstance(uri, str) and not uri.startswith(S3_URI_PREFIX)):
+    if uri is None or uri == '':  # voc-eval3 break
         return None
     prefix = f'{S3_URI_PREFIX}{bucket}/{AVATAR_PREFIX}'
     if not isinstance(uri, str) or not uri.startswith(prefix) or len(uri) == len(prefix):
```

## Red

The test file run on this break; its section, red at its own assertion:

```
________ test_a_typed_avatar_url_names_no_object_and_is_copied_as_it_is ________
voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py:423: in test_a_typed_avatar_url_names_no_object_and_is_copied_as_it_is
    assert report['families']['projects']['objects_copied'] == 4
E   assert 0 == 4

FAILED voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py::test_a_typed_avatar_url_names_no_object_and_is_copied_as_it_is
======================== 1 failed, 164 passed in 31.03s ========================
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

============================== 1 passed in 1.25s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py .   [100%]

============================== 1 passed in 1.03s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py .   [100%]

============================== 1 passed in 1.14s ===============================
```

## Reasons

The readers answer any non-``s3://`` avatar as none (api/projects.py): such a value names no object of the bucket's, so the row is copied with it as it was. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's rebuilt commit and its carries (voc-eval3's lines in voc-lead.md, 12-06 14:35 to 12-07 06:59) and run again here.
