---
item: 7.409.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py::test_a_source_deleted_since_its_copy_leaves_the_copy_for_the_delta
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py::test_a_source_deleted_since_its_copy_leaves_the_copy_for_the_delta
```

## Break

In `voc-datalake/scripts/workspaces/migration_row_objects.py`, `return copier.keyed_digest(data_key, json.dumps({kind: move.target}, separators=(',', ':')))` became `return copier.keyed_digest(data_key, json.dumps({MISSING: move.target}, separators=(',', ':')))`. In my scratch tree at train 18's frozen sha (a2c912d05) with the staged landing fix's nine files copied in from voc-mp-work's index (the tree above, 80f07eda); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_row_objects.py b/voc-datalake/scripts/workspaces/migration_row_objects.py
index fc5fc1b62..e74cb5b1a 100644
--- a/voc-datalake/scripts/workspaces/migration_row_objects.py
+++ b/voc-datalake/scripts/workspaces/migration_row_objects.py
@@ -268,7 +268,7 @@ def missing_digest(data_key: bytes, move: Move, kind: str = MISSING) -> str:
     M3's verify can tell an object the deployment no longer held from a copy lost since, without the key stored; a
     ``removed`` one's of its own kind (``{"removed": key}``), so the verify tells it, an earlier copy left at its key,
     from one never copied."""
-    return copier.keyed_digest(data_key, json.dumps({kind: move.target}, separators=(',', ':')))
+    return copier.keyed_digest(data_key, json.dumps({MISSING: move.target}, separators=(',', ':')))
 
 
 def copy_row_object(s3: Any, bucket: str, ws: str, move: Move, data_key: bytes,
```

## Red

The test file run on this break; its section, red at its own assertion:

```
______ test_a_source_deleted_since_its_copy_leaves_the_copy_for_the_delta ______
voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py:508: in test_a_source_deleted_since_its_copy_leaves_the_copy_for_the_delta
    assert _parts(deployment, 'missing') == [_hmac(deployment, {'removed': f'ws/{deployment.ws}/{EXTRACTED}'})]
E   AssertionError: assert ['92bfd3ecfa1...f9edadbf025c'] == ['1474de485f1...6517185ed565']
E     
E     At index 0 diff: '92bfd3ecfa1e50220f3006805f03dd5c9e028f2c7b129423e11bf9edadbf025c' != '1474de485f157e41d4b3b25c5b01e7e4490b6483f7184eeda3a46517185ed565'
E     Use -v to get more diff

FAILED voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py::test_a_source_deleted_since_its_copy_leaves_the_copy_for_the_delta
======================== 1 failed, 164 passed in 29.89s ========================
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

============================== 1 passed in 1.10s ===============================
```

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

============================== 1 passed in 1.39s ===============================
```

## Reasons

A source the owner deleted after an earlier run copied it: the copy stays (never read as missing), counted ``objects_removed``, and its key's digest recorded of its own kind (``removed``), for M3's delta to drop it as the design says and its verify to tell it from an object never copied. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's rebuilt commit and its carries (voc-eval3's lines in voc-lead.md, 12-06 14:35 to 12-07 06:59) and run again here.
