---
item: 7.542.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_delta_mirror.py::test_a_first_attempts_put_the_deployment_then_dropped_whole_is_deleted_never_another_writers
digest: ad81bbba5fda71af7fbe31ed912728a3571d2a4dadff9be2d54f3b82a1db3096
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

M3's delta mirrors a credential the deployment cleared since M2 (the "mirror" decision, 2026-12-10 09:15; TENETS.md D5 and D8: the delta follows a revocation).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_delta_mirror.py::test_a_first_attempts_put_the_deployment_then_dropped_whole_is_deleted_never_another_writers
```

## Break

In `voc-datalake/lambda/shared/plugin_configs.py`, `{'Put': {'Item': _history_row(table, plugin, replaced, at=at, by=deleted_by),; 'ConditionExpression': 'attribute_not_exists(pk)'}},` became `(nothing)`. In my scratch tree at train 42's freeze (90e5b3a68, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/plugin_configs.py b/voc-datalake/lambda/shared/plugin_configs.py
--- a/voc-datalake/lambda/shared/plugin_configs.py
+++ b/voc-datalake/lambda/shared/plugin_configs.py
@@ -178,8 +178,7 @@
         raise TypeError("a config list is deleted with the deleter's id")
     at = now_iso()
     entries: list[dict[str, Any]] = [
-        {'Put': {'Item': _history_row(table, plugin, replaced, at=at, by=deleted_by),
-                 'ConditionExpression': 'attribute_not_exists(pk)'}},
+
         {'Delete': {'Key': plugin_config_key(table.scope, plugin), **_current_condition(replaced)}}]
     try:
         table.transact_write_items(entries)
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_ test_a_first_attempts_put_the_deployment_then_dropped_whole_is_deleted_never_another_writers _
voc-datalake/lambda/shared/test/test_migrate_copy_delta_mirror.py:125: in test_a_first_attempts_put_the_deployment_then_dropped_whole_is_deleted_never_another_writers
    assert [row['configs'] for row in _history(ios_copied, 'app_reviews_ios')][-1] == listed
E   assert '[{"id": "a1"...: "Example"}]' == '[{"id": "a2"...xample two"}]'
E     
E     - [{"id": "a2", "app_name": "Example two"}]
E     ?           ^                       ----
E     + [{"id": "a1", "app_name": "Example"}]
E     ?           ^
---------------------------- Captured stdout setup -----------------------------
{"level":"INFO","location":"create_default:195","message":"Default created for the migration","timestamp":"2026-12-11 12:00:00,586+0000","service":"test-shared","workspace_id":"ws_01M9JFJY260EPCFHV23HGMX771"}
------------------------------ Captured log setup ------------------------------
INFO     test-shared:platform_workspaces.py:195 Default created for the migration
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_delta_mirror.py::test_a_first_attempts_put_the_deployment_then_dropped_whole_is_deleted_never_another_writers
============================== 1 failed in 1.44s ===============================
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

voc-datalake/lambda/shared/test/test_migrate_copy_delta_mirror.py .      [100%]

============================== 1 passed in 1.39s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_delta_mirror.py .      [100%]

============================== 1 passed in 1.31s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_delta_mirror.py .      [100%]

============================== 1 passed in 1.35s ===============================
```

## Reasons

The rerun's row still names the first attempt's settings whole (``put_before``): once the deployment drops the plugin, a later freeze deletes them (its list kept as a history row), never ``plugin_differs``. Real path: M3's delta of the plugins, design-tools and radar-exa steps (scripts/workspaces/migrate_copy.py) through the store's real wiring over moto's tables, parameters and secrets, and the delete helpers (shared/plugin_configs.py delete_configs, shared/workspace_credentials.py) over moto; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (3 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by me on its commit (voc-mp-c's d4739c64c, voc-lead.md 13:xx), its breaks run again here on the freeze.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
