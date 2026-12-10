---
item: 7.542.00
test: voc-datalake/lambda/shared/test/test_workspace_settings_delete.py::test_a_config_row_changed_since_it_was_read_is_a_conflict_and_kept
digest: 1afa4fca23dc23b5e7806498ce3eca4bb3f737abab871ef6b06aa696184e5e6f
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-c/author
sha: 90e5b3a68d8607c3c9e5b20ec0a9b52c3b424b4e
tree: 054bc08940babfcf88ac8e2c3c2bfb9d2764de35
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

The test file run on this break; its section, red at its own assertion:

```
______ test_a_config_row_changed_since_it_was_read_is_a_conflict_and_kept ______
voc-datalake/lambda/shared/test/test_workspace_settings_delete.py:107: in test_a_config_row_changed_since_it_was_read_is_a_conflict_and_kept
    with pytest.raises(ConflictError):
         ^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   Failed: DID NOT RAISE ConflictError

FAILED voc-datalake/lambda/shared/test/test_workspace_settings_delete.py::test_a_config_row_changed_since_it_was_read_is_a_conflict_and_kept
========================= 1 failed, 31 passed in 9.06s =========================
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

voc-datalake/lambda/shared/test/test_workspace_settings_delete.py .      [100%]

============================== 1 passed in 0.43s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_workspace_settings_delete.py .      [100%]

============================== 1 passed in 0.43s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_workspace_settings_delete.py .      [100%]

============================== 1 passed in 0.44s ===============================
```

## Reasons

`test_a_config_row_changed_since_it_was_read_is_a_conflict_and_kept`: as its name says. Real path: M3's delta of the plugins, design-tools and radar-exa steps (scripts/workspaces/migrate_copy.py) through the store's real wiring over moto's tables, parameters and secrets, and the delete helpers (shared/plugin_configs.py delete_configs, shared/workspace_credentials.py) over moto; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by me on its commit (voc-mp-c's d4739c64c, voc-lead.md 13:xx), its breaks run again here on the freeze.
