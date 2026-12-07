---
item: 7.409.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py::test_a_read_shorter_than_its_object_is_never_put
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py::test_a_read_shorter_than_its_object_is_never_put
```

## Break

In `voc-datalake/scripts/workspaces/migration_objects.py`, `if len(data) != size:; if int(there.get('ContentLength', -1)) != size or headers_digest(_headers(there), _tags(s3, bucket, target)) != (` became `if False:  # voc-eval3 break; if False and headers_digest(_headers(there), _tags(s3, bucket, target)) != (`. In my scratch tree at train 18's frozen sha (a2c912d05) with the staged landing fix's nine files copied in from voc-mp-work's index (the tree above, 80f07eda); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_objects.py b/voc-datalake/scripts/workspaces/migration_objects.py
index 75b42473a..cb1777261 100644
--- a/voc-datalake/scripts/workspaces/migration_objects.py
+++ b/voc-datalake/scripts/workspaces/migration_objects.py
@@ -346,7 +346,7 @@ def _b64_sha256(data: bytes) -> str:
 def _whole(data: bytes, size: int, family: str) -> bytes:
     """``data``, a single put's whole read of its object of ``size`` bytes; ObjectChanged for a read that ended early
     (never a part put: the version listed, a rerun reads it again)."""
-    if len(data) != size:
+    if False:  # voc-eval3 break
         raise ObjectChanged(family)
     return data
 
@@ -392,7 +392,7 @@ def _read_back(s3: Any, bucket: str, target: str, family: str, header_sha: str,
     """The new copy's size, kept headers and tags as S3 now holds them, compared with the source's (ObjectDiffers
     when they are not equal: the step stops)."""
     there = s3.head_object(Bucket=bucket, Key=target)
-    if int(there.get('ContentLength', -1)) != size or headers_digest(_headers(there), _tags(s3, bucket, target)) != (
+    if False and headers_digest(_headers(there), _tags(s3, bucket, target)) != (
             header_sha):
         raise ObjectDiffers(family)
 
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_______________ test_a_read_shorter_than_its_object_is_never_put _______________
voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py:582: in test_a_read_shorter_than_its_object_is_never_put
    with pytest.raises(script.objects.ObjectChanged):
         ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   Failed: DID NOT RAISE ObjectChanged

FAILED voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py::test_a_read_shorter_than_its_object_is_never_put
============================== 1 failed in 0.84s ===============================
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

============================== 1 passed in 0.97s ===============================
```

## Reasons

A GET whose bytes end before the object's length stops before any write (the engine's ObjectChanged): never a part copied, which a rerun would count ``changed``. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's rebuilt commit and its carries (voc-eval3's lines in voc-lead.md, 12-06 14:35 to 12-07 06:59) and run again here.
