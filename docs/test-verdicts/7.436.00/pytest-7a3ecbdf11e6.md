---
item: 7.436.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py::test_each_processed_file_is_copied_where_defaults_import_list_looks_for_it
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py::test_each_processed_file_is_copied_where_defaults_import_list_looks_for_it
```

## Break

In `voc-datalake/scripts/workspaces/migrate_copy.py`, `IMPORT_PROCESSED: import_processed_step, DELTA_GONE: delta_gone_step}` became `IMPORT_PROCESSED: memory_imports_step, DELTA_GONE: delta_gone_step}  # voc-eval3 break`. In my scratch tree at train 26's frozen sha (296ec03c9, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
index 08cf8b99d..a0913f0cb 100644
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -2720,7 +2720,7 @@ STEP_RUNS: Final = {CREATE_DEFAULT: create_default_step, MEMBERS: members_step,
                     **{step: copy_step(step) for step in COPY_STEPS}, PLUGINS: plugins_step,
                     DESIGN_TOOLS: design_tools_step, OBJECTS: objects_step,
                     ENGINEERING_OBJECTS: engineering_objects_step, MEMORY_IMPORTS: memory_imports_step,
-                    IMPORT_PROCESSED: import_processed_step, DELTA_GONE: delta_gone_step}
+                    IMPORT_PROCESSED: memory_imports_step, DELTA_GONE: delta_gone_step}  # voc-eval3 break
 #: The steps that walk pages, given the operator's ``--max-pages``.
 PAGED_STEPS: Final = frozenset({*COPY_STEPS, OBJECTS, ENGINEERING_OBJECTS, MEMORY_IMPORTS, IMPORT_PROCESSED,
                                 DELTA_GONE})
```

## Red

The test file run on this break; its section, red at its own assertion:

```
__ test_each_processed_file_is_copied_where_defaults_import_list_looks_for_it __
voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py:148: in test_each_processed_file_is_copied_where_defaults_import_list_looks_for_it
    assert report['families'] == {'processed': {'read': 1, 'copied': 1, 'already': 0, 'changed': 0}}
E   AssertionError: assert {'memory-impo...'changed': 0}} == {'processed':...'changed': 0}}
E     
E     Left contains 1 more item:
E     {'memory-imports': {'already': 0, 'changed': 0, 'copied': 2, 'read': 2}}
E     Right contains 1 more item:
E     {'processed': {'already': 0, 'changed': 0, 'copied': 1, 'read': 1}}
E     Use -v to get more diff

FAILED voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py::test_each_processed_file_is_copied_where_defaults_import_list_looks_for_it
======================== 5 failed, 506 passed in 8.47s =========================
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

============================== 1 passed in 0.84s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py .       [100%]

============================== 1 passed in 0.84s ===============================
```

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

## Reasons

`test_each_processed_file_is_copied_where_defaults_import_list_looks_for_it`: as its name says. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (5 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 21:52 (12-07), 00:36 and 01:25 (12-08) lines in voc-lead.md) and run again here.
