---
item: 7.435.00
test: voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_the_radar_reviews_are_swept_with_the_radar
digest: 99d2f9e6ccfc7e5cfa10d5c6bfa60d9b6710b8d6b8ae324e6ce4cf4483e1e3a4
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-g/author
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

3h-M2, a blocker family's step: the Radar's reviews move into default (the Mac's 19:43; on voc-mp-c's 7.427.00, the radar step, which the lead carries first).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_the_radar_reviews_are_swept_with_the_radar
```

## Break

In `voc-datalake/lambda/jobs/workspace_delete/sweeps.py`, `owned = radar_owned_pk(ctx.scope)` became `owned = radar_owned_pk(None)  # voc-eval3 break`. In my scratch tree at train 26's frozen sha (296ec03c9, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/jobs/workspace_delete/sweeps.py b/voc-datalake/lambda/jobs/workspace_delete/sweeps.py
index 85dd7b135..3212f1489 100644
--- a/voc-datalake/lambda/jobs/workspace_delete/sweeps.py
+++ b/voc-datalake/lambda/jobs/workspace_delete/sweeps.py
@@ -1398,7 +1398,7 @@ def _settings(ctx: Context) -> Iterator[str]:
 def _radar_partitions(ctx: Context) -> list[str]:
     """The workspace's Radar partitions: the fixed ones, each one its owner list names (read for keys alone; only
     the workspace's), then the list."""
-    owned = radar_owned_pk(ctx.scope)
+    owned = radar_owned_pk(None)  # voc-eval3 break
     listed = sorted({str(row['sk']) for row in ctx.radar.iter_query('pk', owned, **KEYS_ONLY)
                      if ctx.scope.owns(str(row.get('sk') or '')) and row['sk'] != owned})
     return [radar_settings_key('config', workspace=ctx.scope)['pk'], scan_key('LAST', workspace=ctx.scope)['pk'], *listed, owned]
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_______________ test_the_radar_reviews_are_swept_with_the_radar ________________
voc-datalake/lambda/shared/test/test_migrate_default_script.py:1972: in test_the_radar_reviews_are_swept_with_the_radar
    assert 'radar_owned_pk(ctx.scope)' in radar[:radar.index('\ndef ', 1)]
E   assert 'radar_owned_pk(ctx.scope)' in 'def _radar_partitions(ctx: Context) -> list[str]:\n    """The workspace\'s Radar partitions: the fixed ones, each one... is in, when not voc-aggregates (a Context view\'s name).\nPARTITION_FAMILY_TABLES: Final = {\'radar\': \'radar\'}\n\n'

FAILED voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_the_radar_reviews_are_swept_with_the_radar
======================== 1 failed, 314 passed in 3.99s =========================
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

voc-datalake/lambda/shared/test/test_migrate_default_script.py .         [100%]

============================== 1 passed in 0.39s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_default_script.py .         [100%]

============================== 1 passed in 0.39s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_default_script.py .         [100%]

============================== 1 passed in 0.40s ===============================
```

## Reasons

``SWEPT_AS``'s Radar reviews, held by code: every builder of a workspace's review, counter and marker (shared/radar_store.py) is the delete registry's ``radar`` family, and the sweep reads the owner list the writer names each partition in (sweeps.py ``_radar_partitions``). Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 21:52 (12-07), 00:36 and 01:25 (12-08) lines in voc-lead.md) and run again here.
