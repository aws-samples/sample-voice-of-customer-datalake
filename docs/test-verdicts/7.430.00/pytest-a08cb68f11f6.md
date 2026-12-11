---
item: 7.430.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_radar.py::test_settings_over_a_workspaces_limits_refuse_the_step_before_any_write[True-cadence]
digest: 173c8854adebb13794c5ad827b6d22bbbb1cbe73bf17c42a96f052d010112eb7
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-c/author
sha: 688a5a0a4dc7564504f96338befcc35e1d51dfd1
tree: a543effef35e2650fe5631fe1cc747d900fbf677
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M2's three new copy steps (7.427.00-7.429.00) held to voc-eval3's reading (2026-12-07 20:09) and to their first full validate: the board refuses a row whose project default does not hold, the agen…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migrate_copy_radar.py::test_settings_over_a_workspaces_limits_refuse_the_step_before_any_write[True-cadence]'
```

## Break

In `voc-datalake/scripts/workspaces/migration_radar.py`, `validate_settings(item)` became `pass  # voc-eval3 break`. In my scratch tree at train 25's frozen sha (f260f3b6c, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_radar.py b/voc-datalake/scripts/workspaces/migration_radar.py
index 9585855d5..c3b1ddc78 100644
--- a/voc-datalake/scripts/workspaces/migration_radar.py
+++ b/voc-datalake/scripts/workspaces/migration_radar.py
@@ -85,7 +85,7 @@ def _within_limits(sk: str, item: Mapping[str, Any]) -> None:
     ``brands`` list that is not one or holds more than ``MAX_LIST_BRANDS`` brands (shared/radar_brands.py)."""
     if sk == SETTINGS_CONFIG_SK:
         try:
-            validate_settings(item)
+            pass  # voc-eval3 break
         except ValueError:
             raise Refused(RADAR_SETTINGS_OVER_LIMITS) from None
     elif sk == SETTINGS_BRANDS_SK:
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_ test_settings_over_a_workspaces_limits_refuse_the_step_before_any_write[True-cadence] _
voc-datalake/lambda/shared/test/test_migrate_copy_radar.py:206: in test_settings_over_a_workspaces_limits_refuse_the_step_before_any_write
    assert (report['status'], report.get('reason')) == ('refused', 'radar_settings_over_limits'), report
E   AssertionError: {'status': 'ready', 'step': 'radar', 'applied': True, 'checked_at': '2026-12-07T12:00:00+00:00', ...}
E   assert ('ready', None) == ('refused', '..._over_limits')
E     
E     At index 0 diff: 'ready' != 'refused'
E     Use -v to get more diff
---------------------------- Captured stdout setup -----------------------------
{"level":"INFO","location":"create_default:195","message":"Default created for the migration","timestamp":"2026-12-11 12:00:00,617+0000","service":"test-shared","workspace_id":"ws_01M9JFJY34AGVM7QB49TR5D2VX"}
------------------------------ Captured log setup ------------------------------
INFO     test-shared:platform_workspaces.py:195 Default created for the migration
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_radar.py::test_settings_over_a_workspaces_limits_refuse_the_step_before_any_write[True-cadence]
============================== 1 failed in 0.87s ===============================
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

voc-datalake/lambda/shared/test/test_migrate_copy_radar.py .             [100%]

============================== 1 passed in 0.80s ===============================
```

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

## Reasons

A workspace's routes save no settings past shared/radar_settings.py's and radar_brands.py's limits: such a row copied would be one default's own settings page refuses to save back. This case: `True-cadence`. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (8 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's own commits (voc-eval3's 20:47 and 21:52 lines in voc-lead.md, 12-07) and run again here.
- **Re-recorded** by voc-eval3/1: train 26's frozen sha (296ec03c9): the entry moved with the train's edits to the copy engine, M1's families and the files its test reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
