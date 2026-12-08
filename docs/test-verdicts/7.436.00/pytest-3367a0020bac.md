---
item: 7.436.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py::test_import_processed_refuses_once_default_is_no_longer_the_migrations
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py::test_import_processed_refuses_once_default_is_no_longer_the_migrations
```

## Break

In `voc-datalake/scripts/workspaces/migrate_copy.py`, `return _own_default_ready(store, report, dry_run)` became `found, _ours = own_default(store)  # voc-eval3 break: a default no longer the migration's taken; return found if found is not None else _own_default_ready(store, report, dry_run)`. In my scratch tree at train 26's frozen sha (296ec03c9, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
index 08cf8b99d..3c8a5c6e7 100644
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -718,7 +718,8 @@ def _ready_outside_delta(store: Store, report: Reporter,
     done that did not walk."""
     if store.delta:
         return report(m1.REFUSED, reason=DELTA_NOT_BUILT)
-    return _own_default_ready(store, report, dry_run)
+    found, _ours = own_default(store)  # voc-eval3 break: a default no longer the migration's taken
+    return found if found is not None else _own_default_ready(store, report, dry_run)
 
 
 def plugins_step(store: Store, dry_run: Callable[[], Mapping[str, Any]], *, apply: bool, holder: str,
```

## Red

The test file run on this break; its section, red at its own assertion:

```
____ test_import_processed_refuses_once_default_is_no_longer_the_migrations ____
voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py:244: in test_import_processed_refuses_once_default_is_no_longer_the_migrations
    assert report['status'] == 'refused'
E   AssertionError: assert 'ready' == 'refused'
E     
E     - refused
E     + ready

FAILED voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py::test_import_processed_refuses_once_default_is_no_longer_the_migrations
========================= 1 failed, 16 passed in 3.17s =========================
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

============================== 1 passed in 0.83s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py .       [100%]

============================== 1 passed in 0.76s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py .       [100%]

============================== 1 passed in 0.72s ===============================
```

## Reasons

Each copy into the import bucket fires the ingestor, which imports for an active workspace: M2 never runs on one (the step's opening check), so no copy of a processed file is imported again. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 21:52 (12-07), 00:36 and 01:25 (12-08) lines in voc-lead.md) and run again here.
