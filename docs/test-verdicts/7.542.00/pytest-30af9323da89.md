---
item: 7.542.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_delta_mirror.py::test_the_list_a_clear_deletes_is_kept_as_its_history_row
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_delta_mirror.py::test_the_list_a_clear_deletes_is_kept_as_its_history_row
```

## Break

(Refitted to the code as it is now, the same rule: A clear no longer keeps the list it deletes as its history row: the history row is still written (superseded by the deleter) but holds an empty list instead of the deleted one.) In `voc-datalake/lambda/shared/plugin_configs.py`, `{'Put': {'Item': _history_row(table, plugin, replaced, at=at, by=deleted_by),; 'ConditionExpression': 'attribute_not_exists(pk)'}},` became `(nothing)`. In my scratch tree at train 42's freeze (90e5b3a68, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/plugin_configs.py b/voc-datalake/lambda/shared/plugin_configs.py
--- a/voc-datalake/lambda/shared/plugin_configs.py
+++ b/voc-datalake/lambda/shared/plugin_configs.py
@@ -178,7 +178,7 @@
         raise TypeError("a config list is deleted with the deleter's id")
     at = now_iso()
     entries: list[dict[str, Any]] = [
-        {'Put': {'Item': _history_row(table, plugin, replaced, at=at, by=deleted_by),
+        {'Put': {'Item': {**_history_row(table, plugin, replaced, at=at, by=deleted_by), CONFIGS_KEY: '[]'},  # voc-eval3 break
                  'ConditionExpression': 'attribute_not_exists(pk)'}},
         {'Delete': {'Key': plugin_config_key(table.scope, plugin), **_current_condition(replaced)}}]
     try:
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_mirror.py F      [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_delta_mirror.py:155: in test_the_list_a_clear_deletes_is_kept_as_its_history_row
E   assert (['[]'], 'migration') == (['[{"id": "a..., 'migration')
E     
E     At index 0 diff: ['[]'] != ['[{"id": "a1", "app_name": "Example"}]']
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_delta_mirror.py::test_the_list_a_clear_deletes_is_kept_as_its_history_row
========================= 1 failed, 1 warning in 1.61s =========================
```

## Green

After `plugin_configs.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_mirror.py .      [100%]
========================= 1 passed, 1 warning in 1.63s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_mirror.py .      [100%]
========================= 1 passed, 1 warning in 1.54s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_mirror.py .      [100%]
========================= 1 passed, 1 warning in 1.64s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

`test_the_list_a_clear_deletes_is_kept_as_its_history_row`: as its name says. Real path: M3's delta of the plugins, design-tools and radar-exa steps (scripts/workspaces/migrate_copy.py) through the store's real wiring over moto's tables, parameters and secrets, and the delete helpers (shared/plugin_configs.py delete_configs, shared/workspace_credentials.py) over moto; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (3 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by me on its commit (voc-mp-c's d4739c64c, voc-lead.md 13:xx), its breaks run again here on the freeze.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): the replayed Break crashed before the test's own assertion (voc-lead 07:46); the test unchanged, its Break refitted by hand to the same rule, red at its own assertion, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at dd2bfd2a0, tree 25d6973d), for its own evaluator, voc-eval3: train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
