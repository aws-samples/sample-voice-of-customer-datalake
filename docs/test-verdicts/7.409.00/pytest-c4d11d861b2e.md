---
item: 7.409.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py::test_a_head_error_other_than_absent_is_raised_by_the_dry_runs_check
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py::test_a_head_error_other_than_absent_is_raised_by_the_dry_runs_check
```

## Break

In `voc-datalake/scripts/workspaces/migration_objects.py`, `if _error_code(error) in ('404', 'NoSuchKey', 'NotFound'):; return None; raise` became `return None  # voc-eval3 break`. In my scratch tree at train 18's frozen sha (a2c912d05) with the staged landing fix's nine files copied in from voc-mp-work's index (the tree above, 80f07eda); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_objects.py b/voc-datalake/scripts/workspaces/migration_objects.py
index 75b42473a..cb8abd1c3 100644
--- a/voc-datalake/scripts/workspaces/migration_objects.py
+++ b/voc-datalake/scripts/workspaces/migration_objects.py
@@ -382,9 +382,7 @@ def listed_object(s3: Any, bucket: str, key: str) -> Listed | None:
     try:
         head = s3.head_object(Bucket=bucket, Key=key)
     except Exception as error:
-        if _error_code(error) in ('404', 'NoSuchKey', 'NotFound'):
-            return None
-        raise
+        return None  # voc-eval3 break
     return Listed(key, int(head.get('ContentLength', 0)), str(head.get('ETag', '')))
 
 
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_____ test_a_head_error_other_than_absent_is_raised_by_the_dry_runs_check ______
voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py:389: in test_a_head_error_other_than_absent_is_raised_by_the_dry_runs_check
    with pytest.raises(ClientError):
         ^^^^^^^^^^^^^^^^^^^^^^^^^^
E   Failed: DID NOT RAISE ClientError

FAILED voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py::test_a_head_error_other_than_absent_is_raised_by_the_dry_runs_check
======================== 1 failed, 164 passed in 32.98s ========================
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

============================== 1 passed in 0.93s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py .   [100%]

============================== 1 passed in 1.59s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py .   [100%]

============================== 1 passed in 1.08s ===============================
```

## Reasons

`test_a_head_error_other_than_absent_is_raised_by_the_dry_runs_check`: as its name says. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's rebuilt commit and its carries (voc-eval3's lines in voc-lead.md, 12-06 14:35 to 12-07 06:59) and run again here.
