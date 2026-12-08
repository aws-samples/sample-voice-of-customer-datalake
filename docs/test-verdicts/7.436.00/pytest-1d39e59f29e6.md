---
item: 7.436.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py::test_the_memory_step_names_the_import_pages_copy_on_defaults_import_row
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py::test_the_memory_step_names_the_import_pages_copy_on_defaults_import_row
```

## Break

In `voc-datalake/scripts/workspaces/migrate_copy.py`, `return objects.memory_import_key(ws, own)` became `return own  # voc-eval3 break`. In my scratch tree at train 26's frozen sha (296ec03c9, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
index 08cf8b99d..efa9e49a5 100644
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -1178,7 +1178,7 @@ def _import_page_key(item: Mapping[str, Any]) -> str:
     if key != own:
         raise copier.ItemRefused('memory', UNKNOWN_IMPORT_KEY)
     try:
-        return objects.memory_import_key(ws, own)
+        return own  # voc-eval3 break
     except ValueError as error:
         raise copier.ItemRefused('memory', UNKNOWN_IMPORT_KEY) from error
 
```

## Red

The test file run on this break; its section, red at its own assertion:

```
___ test_the_memory_step_names_the_import_pages_copy_on_defaults_import_row ____
voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py:259: in test_the_memory_step_names_the_import_pages_copy_on_defaults_import_row
    assert copied['s3_key'] == import_object_key('imp_0123abcd', workspace=WorkspaceScope(ws))
E   AssertionError: assert 'memory-impor...0123abcd.json' == 'ws/ws_01M986...0123abcd.json'
E     
E     - ws/ws_01M98602E47SBH5HYT2TQGZP8M/memory-imports/imp_0123abcd.json
E     + memory-imports/imp_0123abcd.json

FAILED voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py::test_the_memory_step_names_the_import_pages_copy_on_defaults_import_row
======================== 1 failed, 510 passed in 7.96s =========================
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

============================== 1 passed in 0.42s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py .       [100%]

============================== 1 passed in 0.40s ===============================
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

The import's record named its page's deployment key: default's copy names the key the page is copied to, so no row of default names a key default does not hold (both readers rebuild it from the id: they find the same). Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 21:52 (12-07), 00:36 and 01:25 (12-08) lines in voc-lead.md) and run again here.
