---
item: 7.542.00
test: voc-datalake/lambda/shared/test/test_workspace_settings_delete.py::test_a_config_row_changed_since_it_was_read_is_a_conflict_and_kept
digest: 60309c7d5625f1440ad4a91697447acef3573833c749015ca22d98583a675c78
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_workspace_settings_delete.py::test_a_config_row_changed_since_it_was_read_is_a_conflict_and_kept
```

## Break

In `voc-datalake/lambda/shared/plugin_configs.py`, `{'Delete': {'Key': plugin_config_key(table.scope, plugin), **_current_condition(replaced)}}]` became `{'Delete': {'Key': plugin_config_key(table.scope, plugin)}}]  # voc-eval3 break`. In my scratch tree at train 42's freeze (90e5b3a68, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/plugin_configs.py b/voc-datalake/lambda/shared/plugin_configs.py
--- a/voc-datalake/lambda/shared/plugin_configs.py
+++ b/voc-datalake/lambda/shared/plugin_configs.py
@@ -180,7 +180,7 @@
     entries: list[dict[str, Any]] = [
         {'Put': {'Item': _history_row(table, plugin, replaced, at=at, by=deleted_by),
                  'ConditionExpression': 'attribute_not_exists(pk)'}},
-        {'Delete': {'Key': plugin_config_key(table.scope, plugin), **_current_condition(replaced)}}]
+        {'Delete': {'Key': plugin_config_key(table.scope, plugin)}}]  # voc-eval3 break
     try:
         table.transact_write_items(entries)
     except ClientError as error:
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
______ test_a_config_row_changed_since_it_was_read_is_a_conflict_and_kept ______
voc-datalake/lambda/shared/test/test_workspace_settings_delete.py:107: in test_a_config_row_changed_since_it_was_read_is_a_conflict_and_kept
    with pytest.raises(ConflictError):
         ^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   Failed: DID NOT RAISE ConflictError
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_workspace_settings_delete.py::test_a_config_row_changed_since_it_was_read_is_a_conflict_and_kept
============================== 1 failed in 0.50s ===============================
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

voc-datalake/lambda/shared/test/test_workspace_settings_delete.py .      [100%]

============================== 1 passed in 0.48s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_workspace_settings_delete.py .      [100%]

============================== 1 passed in 0.48s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_workspace_settings_delete.py .      [100%]

============================== 1 passed in 0.51s ===============================
```

## Reasons

`test_a_config_row_changed_since_it_was_read_is_a_conflict_and_kept`: as its name says. Real path: M3's delta of the plugins, design-tools and radar-exa steps (scripts/workspaces/migrate_copy.py) through the store's real wiring over moto's tables, parameters and secrets, and the delete helpers (shared/plugin_configs.py delete_configs, shared/workspace_credentials.py) over moto; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by me on its commit (voc-mp-c's d4739c64c, voc-lead.md 13:xx), its breaks run again here on the freeze.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
