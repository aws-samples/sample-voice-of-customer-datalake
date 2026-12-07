---
item: 7.409.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py::test_a_row_objects_copy_is_only_ever_under_defaults_own_prefix[another-workspace]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py::test_a_row_objects_copy_is_only_ever_under_defaults_own_prefix[another-workspace]'
```

## Break

In `voc-datalake/scripts/workspaces/migration_objects.py`, `target = copy_key(ws, listed.key) if target is None else (placed or row_target)(ws, target)` became `target = copy_key(ws, listed.key) if target is None else target`. In my scratch tree at train 18's frozen sha (a2c912d05) with the staged landing fix's nine files copied in from voc-mp-work's index (the tree above, 80f07eda); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_objects.py b/voc-datalake/scripts/workspaces/migration_objects.py
index 75b42473a..009f4877a 100644
--- a/voc-datalake/scripts/workspaces/migration_objects.py
+++ b/voc-datalake/scripts/workspaces/migration_objects.py
@@ -283,7 +283,7 @@ def copy_object(s3: Any, bucket: str, ws: str, family: str, listed: Listed,
     rewritten, and the rewritten bytes are what is hashed, put, compared with a copy already there and read back
     (their size)."""
     try:
-        target = copy_key(ws, listed.key) if target is None else (placed or row_target)(ws, target)
+        target = copy_key(ws, listed.key) if target is None else target
     except ValueError as error:
         raise ObjectRefused(family) from error
     if rewrite is not None and listed.size > SINGLE_PUT_MAX:
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_ test_a_row_objects_copy_is_only_ever_under_defaults_own_prefix[another-workspace] _
voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py:199: in test_a_row_objects_copy_is_only_ever_under_defaults_own_prefix
    with pytest.raises(script.objects.ObjectRefused):
         ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   Failed: DID NOT RAISE ObjectRefused

FAILED voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py::test_a_row_objects_copy_is_only_ever_under_defaults_own_prefix[another-workspace]
================== 11 failed, 692 passed in 63.45s (0:01:03) ===================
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

============================== 1 passed in 1.45s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py .   [100%]

============================== 1 passed in 2.55s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py .   [100%]

============================== 1 passed in 0.93s ===============================
```

## Reasons

The engine copies a row object to the move's own target only under default's prefix, its segments plain (migration_objects.py ``row_target``): ObjectRefused otherwise, nothing written. This case: `another-workspace`. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (11 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's rebuilt commit and its carries (voc-eval3's lines in voc-lead.md, 12-06 14:35 to 12-07 06:59) and run again here.
