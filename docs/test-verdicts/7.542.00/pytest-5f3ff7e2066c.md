---
item: 7.542.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_delta_mirror.py::test_a_plugin_out_of_the_ceiling_whose_settings_the_deployment_holds_stops_and_is_kept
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_delta_mirror.py::test_a_plugin_out_of_the_ceiling_whose_settings_the_deployment_holds_stops_and_is_kept
```

## Break

In `voc-datalake/scripts/workspaces/migrate_copy.py`, `if kept:` became `if False:  # voc-eval3 break`. In my scratch tree at train 42's freeze (90e5b3a68, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -1218,7 +1218,7 @@
         return
     if not (key and ours):
         raise copier.FamilyDiffers(plugin)
-    if kept:
+    if False:  # voc-eval3 break
         raise _SettingsGone(plugin)
     plan.clear[plugin] = copier.keyed_digest(key, copier.canonical(there))
     plan.clear_keys[plugin] = {**plan.clear_keys.get(plugin, {}), **key_digests(key, there)}
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_mirror.py F      [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_delta_mirror.py:221: in test_a_plugin_out_of_the_ceiling_whose_settings_the_deployment_holds_stops_and_is_kept
voc-datalake/lambda/shared/test/test_migrate_copy_delta_mirror.py:213: in _stops_by_name_and_keeps_github
E   AssertionError: assert ('ready', None, None) == ('refused', '...ithub_issues')
E     
E     At index 0 diff: 'ready' != 'refused'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_delta_mirror.py::test_a_plugin_out_of_the_ceiling_whose_settings_the_deployment_holds_stops_and_is_kept
========================= 1 failed, 1 warning in 1.54s =========================
```

## Green

After `migrate_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_mirror.py .      [100%]
========================= 1 passed, 1 warning in 1.55s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_mirror.py .      [100%]
========================= 1 passed, 1 warning in 1.52s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_mirror.py .      [100%]
========================= 1 passed, 1 warning in 1.60s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

A source turned off is not its credentials cleared: the shared secret still holds github_issues' settings, the ceiling no longer lists it, so the delta stops by name (dry run and apply) and deletes nothing. Real path: M3's delta of the plugins, design-tools and radar-exa steps (scripts/workspaces/migrate_copy.py) through the store's real wiring over moto's tables, parameters and secrets, and the delete helpers (shared/plugin_configs.py delete_configs, shared/workspace_credentials.py) over moto; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by me on its commit (voc-mp-c's d4739c64c, voc-lead.md 13:xx), its breaks run again here on the freeze.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at dd2bfd2a0, tree 25d6973d), for its own evaluator, voc-eval3: train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
