---
item: 7.409.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py::test_a_read_shorter_than_its_object_is_never_put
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

The recorded break replayed on this tree; the test red at its own assertion:

```
_______________ test_a_read_shorter_than_its_object_is_never_put _______________
voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py:613: in test_a_read_shorter_than_its_object_is_never_put
    with pytest.raises(script.objects.ObjectChanged):
         ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   Failed: DID NOT RAISE ObjectChanged
---------------------------- Captured stdout setup -----------------------------
{"level":"INFO","location":"create_default:191","message":"Default created for the migration","timestamp":"2026-12-07 12:00:00,525+0000","service":"test-shared","workspace_id":"ws_01M9860209KQA1HYNGQM79FH0C"}
------------------------------ Captured log setup ------------------------------
INFO     test-shared:platform_workspaces.py:191 Default created for the migration
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py::test_a_read_shorter_than_its_object_is_never_put
============================== 1 failed in 0.75s ===============================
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

============================== 1 passed in 0.74s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py .   [100%]

============================== 1 passed in 0.75s ===============================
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

## Reasons

A GET whose bytes end before the object's length stops before any write (the engine's ObjectChanged): never a part copied, which a rerun would count ``changed``. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's rebuilt commit and its carries (voc-eval3's lines in voc-lead.md, 12-06 14:35 to 12-07 06:59) and run again here.
- **Re-recorded** by voc-eval3/1: train 20's frozen sha (23b785e67) with its two staged landing fixes (tree a3dcd59f): the entry moved with 7.421.00's and the fixes' edits; the verdict's own multi-hunk break applied again by its hunks' exact context (their line numbers moved) The Break above is the recorded one, replayed; the Red and Green above are this run's.
