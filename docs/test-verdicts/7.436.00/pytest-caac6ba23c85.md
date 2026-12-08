---
item: 7.436.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py::test_memory_imports_keeps_its_own_checkpoint_apart_from_the_objects_step
digest: 45bde3ea0207fc88de1b82683a1be3a44e550494c7282fb83c7a139d822ad1c5
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-h/author
sha: 296ec03c9d7ac5845da076f26c9b5b21cc3de85a
tree: 61b26226a97ab64bf130423aa71082431de16b50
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

The test file run on this break; its section, red at its own assertion:

```
___ test_memory_imports_keeps_its_own_checkpoint_apart_from_the_objects_step ___
voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py:136: in test_memory_imports_keeps_its_own_checkpoint_apart_from_the_objects_step
    assert not _keys(deployment.s3, RAW, f'ws/{deployment.ws}/memory-imports/')
E   AssertionError: assert not {'ws/ws_01M9ARCSV97ET6WDJFCK3ZN7SB/memory-imports/imp_0123abcd.json': 1, 'ws/ws_01M9ARCSV97ET6WDJFCK3ZN7SB/memory-imports/imp_4567cdef.json': 1}
E    +  where {'ws/ws_01M9ARCSV97ET6WDJFCK3ZN7SB/memory-imports/imp_0123abcd.json': 1, 'ws/ws_01M9ARCSV97ET6WDJFCK3ZN7SB/memory-imports/imp_4567cdef.json': 1} = _keys(<botocore.client.S3 object at 0xfb05a15eaf90>, 'raw-bucket-s3p', 'ws/ws_01M9ARCSV97ET6WDJFCK3ZN7SB/memory-imports/')
E    +    where <botocore.client.S3 object at 0xfb05a15eaf90> = namespace(store=Store(default_holder=<function store_for.<locals>.<lambda> at 0xfb059fa0eae0>, meta=<function store_fo...paces'), aggregates=dynamodb.Table(name='voc-aggregates'), tables={}, s3=<botocore.client.S3 object at 0xfb05a15eaf90>).s3

FAILED voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py::test_memory_imports_keeps_its_own_checkpoint_apart_from_the_objects_step
========================= 1 failed, 16 passed in 3.34s =========================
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

voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py .       [100%]

============================== 1 passed in 0.79s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py .       [100%]

============================== 1 passed in 0.81s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py .       [100%]

============================== 1 passed in 0.81s ===============================
```

## Reasons

A done ``objects`` walk is never walked again, so the new prefix has a step (and a checkpoint) of its own. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 21:52 (12-07), 00:36 and 01:25 (12-08) lines in voc-lead.md) and run again here.
