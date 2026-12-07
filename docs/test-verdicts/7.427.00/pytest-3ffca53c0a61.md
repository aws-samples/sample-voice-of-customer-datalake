---
item: 7.427.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_radar.py::test_every_row_moves_under_defaults_prefix_as_it_is
digest: a45fafcb0e878f53a1fc0a2b25399ef88494a331c763d9633d596bfa185dd373
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-c/author
sha: f260f3b6c263efdb50dd476d1c767639204ccf8d
tree: cca153431ac931ec58d47cdef2107e3df106acd8
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M2's copy of the deployment's Radar into default: its scan, each brand's scan state and release timeline, and the settings a workspace has of its own.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_radar.py::test_every_row_moves_under_defaults_prefix_as_it_is
```

## Break

In `voc-datalake/scripts/workspaces/migration_radar.py`, `return item` became `return {k: v for k, v in item.items() if k != 'feature'}  # voc-eval3 break: a release copied without its feature`. In my scratch tree at train 25's frozen sha (f260f3b6c, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_radar.py b/voc-datalake/scripts/workspaces/migration_radar.py
index 9585855d5..35d2b8329 100644
--- a/voc-datalake/scripts/workspaces/migration_radar.py
+++ b/voc-datalake/scripts/workspaces/migration_radar.py
@@ -74,7 +74,7 @@ def radar_item(item: dict[str, Any]) -> dict[str, Any]:
                 raise Refused(RADAR_BRAND_MALFORMED)
             if head == SCAN_BRAND_PREFIX and sk != BRAND_STATE_SK:
                 raise Refused(UNKNOWN_RADAR_ROW)
-            return item
+            return {k: v for k, v in item.items() if k != 'feature'}  # voc-eval3 break: a release copied without its feature
     _within_limits(sk, item)
     return item  # SETTINGS#radar's config, brands and version (the family's forms admit no other)
 
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_____________ test_every_row_moves_under_defaults_prefix_as_it_is ______________
voc-datalake/lambda/shared/test/test_migrate_copy_radar.py:90: in test_every_row_moves_under_defaults_prefix_as_it_is
    assert (release['feature'], release['urls'], release['migrated_from']) == (
            ^^^^^^^^^^^^^^^^^^
E   KeyError: 'feature'

FAILED voc-datalake/lambda/shared/test/test_migrate_copy_radar.py::test_every_row_moves_under_defaults_prefix_as_it_is
========================= 1 failed, 37 passed in 7.36s =========================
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

voc-datalake/lambda/shared/test/test_migrate_copy_radar.py .             [100%]

============================== 1 passed in 0.77s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_radar.py .             [100%]

============================== 1 passed in 0.83s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_radar.py .             [100%]

============================== 1 passed in 0.80s ===============================
```

## Reasons

`test_every_row_moves_under_defaults_prefix_as_it_is`: as its name says. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's own commits (voc-eval3's 20:47 and 21:52 lines in voc-lead.md, 12-07) and run again here.
