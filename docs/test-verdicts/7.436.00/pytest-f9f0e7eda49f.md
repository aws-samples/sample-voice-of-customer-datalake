---
item: 7.436.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py::test_m1_no_longer_holds_on_either_prefix_now_they_have_a_step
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py::test_m1_no_longer_holds_on_either_prefix_now_they_have_a_step
```

## Break

In `voc-datalake/scripts/workspaces/migration_quiet.py`, `'memory-imports/', 'import:processed/'})` became `'memory-imports/'})  # voc-eval3 break`. In my scratch tree at train 26's frozen sha (296ec03c9, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_quiet.py b/voc-datalake/scripts/workspaces/migration_quiet.py
index 2ff0b1b2c..1345bc911 100644
--- a/voc-datalake/scripts/workspaces/migration_quiet.py
+++ b/voc-datalake/scripts/workspaces/migration_quiet.py
@@ -512,7 +512,7 @@ STEPPED_PREFIXES: Final = frozenset({'raw/', 'silver/', 'avatars/', 'projects/',
                                      # (migration_objects.py ``MEMORY_IMPORTS_PREFIXES``, ``PROCESSED_PREFIXES``), the
                                      # import bucket's by the name M1 reports it under (migrate_default.py
                                      # ``object_counts``: ``import:``)
-                                     'memory-imports/', 'import:processed/'})
+                                     'memory-imports/'})  # voc-eval3 break
 
 
 def awaiting_step(name: str, kind: str) -> bool:
```

## Red

The test file run on this break; its section, red at its own assertion:

```
________ test_m1_no_longer_holds_on_either_prefix_now_they_have_a_step _________
voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py:275: in test_m1_no_longer_holds_on_either_prefix_now_they_have_a_step
    assert {'memory-imports/', 'import:processed/'} <= quiet.STEPPED_PREFIXES
E   AssertionError: assert {'import:proc...ory-imports/'} <= frozenset({'a... 'raw/', ...})
E     
E     Extra items in the left set:
E     'import:processed/'

FAILED voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py::test_m1_no_longer_holds_on_either_prefix_now_they_have_a_step
======================== 4 failed, 507 passed in 8.64s =========================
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

============================== 1 passed in 0.39s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py .       [100%]

============================== 1 passed in 0.39s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py .       [100%]

============================== 1 passed in 0.39s ===============================
```

## Reasons

`test_m1_no_longer_holds_on_either_prefix_now_they_have_a_step`: as its name says. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (4 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 21:52 (12-07), 00:36 and 01:25 (12-08) lines in voc-lead.md) and run again here.
