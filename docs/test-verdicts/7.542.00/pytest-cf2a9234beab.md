---
item: 7.542.00
test: voc-datalake/lambda/shared/test/test_workspace_settings_delete.py::test_another_workspaces_row_is_never_reached
digest: 80d5248fbb165ef04e7ecca8a64cbca86f1ebb9c374c451dbff522db756cec37
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-c/author
sha: e25cf6149
tree: c3c8540fc1306be5483958bff5eed7c0f6b85998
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_workspace_settings_delete.py::test_another_workspaces_row_is_never_reached
```

## Break

In `voc-datalake/lambda/shared/plugin_configs.py`, `(nothing)` became `for item in table._unscoped_table.scan()['Items']:  # voc-eval3 break; if item['sk'] == plugin_config_key(table.scope, plugin)['sk']:; table._unscoped_table.delete_item(Key={'pk': item['pk'], 'sk': item['sk']})`. In my scratch tree at train 42's freeze (90e5b3a68, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/plugin_configs.py b/voc-datalake/lambda/shared/plugin_configs.py
--- a/voc-datalake/lambda/shared/plugin_configs.py
+++ b/voc-datalake/lambda/shared/plugin_configs.py
@@ -183,6 +183,9 @@
         {'Delete': {'Key': plugin_config_key(table.scope, plugin), **_current_condition(replaced)}}]
     try:
         table.transact_write_items(entries)
+        for item in table._unscoped_table.scan()['Items']:  # voc-eval3 break
+            if item['sk'] == plugin_config_key(table.scope, plugin)['sk']:
+                table._unscoped_table.delete_item(Key={'pk': item['pk'], 'sk': item['sk']})
     except ClientError as error:
         if _lost_race(error):
             raise ConflictError(CONFIG_CHANGED) from error
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_workspace_settings_delete.py F      [100%]
voc-datalake/lambda/shared/test/test_workspace_settings_delete.py:125: in test_another_workspaces_row_is_never_reached
E   assert None is not None
FAILED voc-datalake/lambda/shared/test/test_workspace_settings_delete.py::test_another_workspaces_row_is_never_reached
========================= 1 failed, 1 warning in 0.50s =========================
```

## Green

After `plugin_configs.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_workspace_settings_delete.py .      [100%]
========================= 1 passed, 1 warning in 0.45s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_workspace_settings_delete.py .      [100%]
========================= 1 passed, 1 warning in 0.45s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_workspace_settings_delete.py .      [100%]
========================= 1 passed, 1 warning in 0.44s =========================
```

## Reasons

`test_another_workspaces_row_is_never_reached`: as its name says. Real path: M3's delta of the plugins, design-tools and radar-exa steps (scripts/workspaces/migrate_copy.py) through the store's real wiring over moto's tables, parameters and secrets, and the delete helpers (shared/plugin_configs.py delete_configs, shared/workspace_credentials.py) over moto; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by me on its commit (voc-mp-c's d4739c64c, voc-lead.md 13:xx), its breaks run again here on the freeze.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149, tree c3c8540f), for its own evaluator, voc-eval3: train 7.616.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
