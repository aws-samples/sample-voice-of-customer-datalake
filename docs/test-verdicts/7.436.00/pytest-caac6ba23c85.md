---
item: 7.436.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py::test_memory_imports_keeps_its_own_checkpoint_apart_from_the_objects_step
digest: f55762a4d086b1df3cc21fb481cbfd4665951b969107d0ebc14002acb55b883c
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-h/author
sha: 740b2ee67d10e00388c7fb8af9e69e862619880e
tree: 1b6b4f4fa64ff5445b17c40386d4edb929c7b4f9
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M2's two S3 prefixes with no step: migrate_copy.py memory-imports copies the raw data bucket's import pages and import-processed the import bucket's archived files into default, so M1 no longer re…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py::test_memory_imports_keeps_its_own_checkpoint_apart_from_the_objects_step
```

## Break

In `voc-datalake/scripts/workspaces/migration_objects.py`, `COPY_PREFIXES: Final[Mapping[str, str]] = {'raw': 'raw/', 'silver': 'silver/'}` became `COPY_PREFIXES: Final[Mapping[str, str]] = {'raw': 'raw/', 'silver': 'silver/', 'memory-imports': 'memory-imports/'}  # voc-eval3 break`. In my scratch tree at train 26's frozen sha (296ec03c9, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_objects.py b/voc-datalake/scripts/workspaces/migration_objects.py
index c11451d10..9a78d142a 100644
--- a/voc-datalake/scripts/workspaces/migration_objects.py
+++ b/voc-datalake/scripts/workspaces/migration_objects.py
@@ -64,7 +64,7 @@ sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'lambda'))  # share
 from shared.ws_repo import has_plain_segments
 
 #: The prefixes the step copies, in the walk's order, each the name of its "family" in the checkpoint and the report.
-COPY_PREFIXES: Final[Mapping[str, str]] = {'raw': 'raw/', 'silver': 'silver/'}
+COPY_PREFIXES: Final[Mapping[str, str]] = {'raw': 'raw/', 'silver': 'silver/', 'memory-imports': 'memory-imports/'}  # voc-eval3 break
 #: The keys one listing page reads (ListObjectsV2's own maximum), one page a hold of the migration lock.
 PAGE_KEYS: Final = 1000
 #: The bytes after which a page ends (its next page starting after the last object it read; that object may carry it
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
___ test_memory_imports_keeps_its_own_checkpoint_apart_from_the_objects_step ___
voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py:142: in test_memory_imports_keeps_its_own_checkpoint_apart_from_the_objects_step
    assert not _keys(deployment.s3, RAW, f'ws/{deployment.ws}/memory-imports/')
E   AssertionError: assert not {'ws/ws_01M9DASFYTEY4VH3XMRNCZVH4S/memory-imports/imp_0123abcd.json': 1, 'ws/ws_01M9DASFYTEY4VH3XMRNCZVH4S/memory-imports/imp_4567cdef.json': 1}
E    +  where {'ws/ws_01M9DASFYTEY4VH3XMRNCZVH4S/memory-imports/imp_0123abcd.json': 1, 'ws/ws_01M9DASFYTEY4VH3XMRNCZVH4S/memory-imports/imp_4567cdef.json': 1} = _keys(<botocore.client.S3 object at 0xf95e8c911d30>, 'raw-bucket-s3p', 'ws/ws_01M9DASFYTEY4VH3XMRNCZVH4S/memory-imports/')
E    +    where <botocore.client.S3 object at 0xf95e8c911d30> = namespace(store=Store(default_holder=<function store_for.<locals>.<lambda> at 0xf95e8c54b530>, meta=<function store_fo...paces'), aggregates=dynamodb.Table(name='voc-aggregates'), tables={}, s3=<botocore.client.S3 object at 0xf95e8c911d30>).s3
---------------------------- Captured stdout setup -----------------------------
{"level":"INFO","location":"create_default:195","message":"Default created for the migration","timestamp":"2026-12-09 12:00:00,477+0000","service":"test-shared","workspace_id":"ws_01M9DASFYTEY4VH3XMRNCZVH4S"}
------------------------------ Captured log setup ------------------------------
INFO     test-shared:platform_workspaces.py:195 Default created for the migration
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py::test_memory_imports_keeps_its_own_checkpoint_apart_from_the_objects_step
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

voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py .       [100%]

============================== 1 passed in 0.74s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py .       [100%]

============================== 1 passed in 0.73s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py .       [100%]

============================== 1 passed in 0.71s ===============================
```

## Reasons

A done ``objects`` walk is never walked again, so the new prefix has a step (and a checkpoint) of its own. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 21:52 (12-07), 00:36 and 01:25 (12-08) lines in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: train 28's frozen sha (f8fa1920e) with voc-lead's four landing fixes staged (tree b769940a): the entry moved with the train's edits to the files its test reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 34's frozen sha (740b2ee67, nothing staged): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
