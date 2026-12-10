---
item: 7.542.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_delta_mirror.py::test_a_clear_cut_short_between_its_deletes_is_finished_by_the_next_pass
digest: 580a605108d047ffb9684d2fe04fac708f5a391c8581e45174eac22b281f0638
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_delta_mirror.py::test_a_clear_cut_short_between_its_deletes_is_finished_by_the_next_pass
```

## Break

In `voc-datalake/scripts/workspaces/migrate_copy.py`, `ours = (is_ours(key, there, recorded.get(plugin, frozenset())); or _left_of_a_clear(key, there, clearing.get(plugin, set())))` became `ours = is_ours(key, there, recorded.get(plugin, frozenset()))  # voc-eval3 break`. In my scratch tree at train 42's freeze (90e5b3a68, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -1094,8 +1094,7 @@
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

The test file run on this break; its section, red at its own assertion:

```
___ test_a_clear_cut_short_between_its_deletes_is_finished_by_the_next_pass ____
voc-datalake/lambda/shared/test/test_migrate_copy_delta_mirror.py:135: in test_a_clear_cut_short_between_its_deletes_is_finished_by_the_next_pass
    assert (report['status'], plugins._parameter(ios_copied, 'app_reviews_ios')) == ('ready', None)
E   AssertionError: assert ('refused', {...le-key-id-1'}) == ('ready', None)
E     
E     At index 0 diff: 'refused' != 'ready'
E     Use -v to get more diff

FAILED voc-datalake/lambda/shared/test/test_migrate_copy_delta_mirror.py::test_a_clear_cut_short_between_its_deletes_is_finished_by_the_next_pass
========================= 2 failed, 30 passed in 9.45s =========================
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

voc-datalake/lambda/shared/test/test_migrate_copy_delta_mirror.py .      [100%]

============================== 1 passed in 1.24s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_delta_mirror.py .      [100%]

============================== 1 passed in 1.25s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_delta_mirror.py .      [100%]

============================== 1 passed in 1.25s ===============================
```

## Reasons

The list deleted, the credentials' delete failed: default holds a part the record names clearing, so the next pass finishes the delete rather than reading it as another writer's. Real path: M3's delta of the plugins, design-tools and radar-exa steps (scripts/workspaces/migrate_copy.py) through the store's real wiring over moto's tables, parameters and secrets, and the delete helpers (shared/plugin_configs.py delete_configs, shared/workspace_credentials.py) over moto; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by me on its commit (voc-mp-c's d4739c64c, voc-lead.md 13:xx), its breaks run again here on the freeze.
