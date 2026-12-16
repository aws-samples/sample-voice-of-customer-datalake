---
item: 7.542.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_delta_mirror.py::test_what_is_left_of_a_clear_is_put_again_once_the_deployment_re_adds_the_plugin
digest: 743d27c6508f24a376ab7dbdf0ed8bde566d5cf517621f7090ad7a01b8736b83
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-c/author
sha: dd2bfd2a0
tree: 25d6973d9e1b3ac29043c2697a8645dc1185b541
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_delta_mirror.py::test_what_is_left_of_a_clear_is_put_again_once_the_deployment_re_adds_the_plugin
```

## Break

In `voc-datalake/scripts/workspaces/migrate_copy.py`, `ours = (is_ours(key, there, recorded.get(plugin, frozenset())); or _left_of_a_clear(key, there, clearing.get(plugin, set())))` became `ours = is_ours(key, there, recorded.get(plugin, frozenset()))  # voc-eval3 break`. In my scratch tree at train 42's freeze (90e5b3a68, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -1307,8 +1307,7 @@
     for plugin in sorted(set(settings) | set(recorded)):
         values = settings.get(plugin)
         there = store.default_plugin_values(ws, plugin)
-        ours = (is_ours(key, there, recorded.get(plugin, frozenset()))
-                or _left_of_a_clear(key, there, clearing.get(plugin, set())))
+        ours = is_ours(key, there, recorded.get(plugin, frozenset()))  # voc-eval3 break
         if values is None:
             _plan_clear(plan, key, plugin, there, ours,
                         kept=any(name.startswith(f'{plugin}_') for name in secret_names))
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_mirror.py F      [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_delta_mirror.py:266: in test_what_is_left_of_a_clear_is_put_again_once_the_deployment_re_adds_the_plugin
E   AssertionError: assert ('refused', 0) == ('ready', 1)
E     
E     At index 0 diff: 'refused' != 'ready'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_delta_mirror.py::test_what_is_left_of_a_clear_is_put_again_once_the_deployment_re_adds_the_plugin
========================= 1 failed, 1 warning in 1.58s =========================
```

## Green

After `migrate_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_mirror.py .      [100%]
========================= 1 passed, 1 warning in 1.60s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_mirror.py .      [100%]
========================= 1 passed, 1 warning in 1.61s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_mirror.py .      [100%]
========================= 1 passed, 1 warning in 1.55s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

The deployment re-adds the plugin before the next pass: what is left of the migration's own clear is put again with the deployment's settings, never read as another writer's. Real path: M3's delta of the plugins, design-tools and radar-exa steps (scripts/workspaces/migrate_copy.py) through the store's real wiring over moto's tables, parameters and secrets, and the delete helpers (shared/plugin_configs.py delete_configs, shared/workspace_credentials.py) over moto; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by me on its commit (voc-mp-c's d4739c64c, voc-lead.md 13:xx), its breaks run again here on the freeze.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at dd2bfd2a0, tree 25d6973d), for its own evaluator, voc-eval3: train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
