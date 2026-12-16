---
item: 7.542.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_delta_mirror.py::test_settings_a_delta_copied_and_the_deployment_then_cleared_are_deleted_by_a_later_delta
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_delta_mirror.py::test_settings_a_delta_copied_and_the_deployment_then_cleared_are_deleted_by_a_later_delta
```

## Break

In `voc-datalake/lambda/shared/workspace_credentials.py`, `_delete_parameter(client, credentials_parameter_name(prefix, ws, plugin))` became `_delete_parameter(client, credentials_parameter_name(prefix, ws, plugin) + 'x')  # voc-eval3 break`. In my scratch tree at train 42's freeze (90e5b3a68, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/workspace_credentials.py b/voc-datalake/lambda/shared/workspace_credentials.py
--- a/voc-datalake/lambda/shared/workspace_credentials.py
+++ b/voc-datalake/lambda/shared/workspace_credentials.py
@@ -197,7 +197,7 @@
     """Delete ``plugin``'s credentials parameter in workspace ``ws`` (M3's delta mirroring a plugin whose settings the
     deployment cleared, the 2026-12-10 "mirror" decision): that one name only, built first (a bad prefix, id or plugin id
     is a ``ValueError`` before any call)."""
-    _delete_parameter(client, credentials_parameter_name(prefix, ws, plugin))
+    _delete_parameter(client, credentials_parameter_name(prefix, ws, plugin) + 'x')  # voc-eval3 break
 
 
 def delete_design_tools(client: Any, prefix: str, ws: str) -> None:
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_mirror.py F      [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_delta_mirror.py:109: in test_settings_a_delta_copied_and_the_deployment_then_cleared_are_deleted_by_a_later_delta
E   AssertionError: assert {'token': 'example-token-0123', 'webhook_secret': 'example-webhook-secret'} is None
E    +  where {'token': 'example-token-0123', 'webhook_secret': 'example-webhook-secret'} = <function _parameter at 0xfd4c69d11b10>(namespace(store=Store(default_holder=<function store_for.<locals>.<lambda> at 0xfd4c65370880>, meta=<function store_fo...voc-workspaces'), aggregates=dynamodb.Table(name='voc-aggregates'), ssm=<botocore.client.SSM object at 0xfd4c657b8c20>), 'github_issues')
E    +    where <function _parameter at 0xfd4c69d11b10> = plugins._parameter
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_delta_mirror.py::test_settings_a_delta_copied_and_the_deployment_then_cleared_are_deleted_by_a_later_delta
========================= 1 failed, 1 warning in 1.64s =========================
```

## Green

After `workspace_credentials.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_mirror.py .      [100%]
========================= 1 passed, 1 warning in 1.53s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_mirror.py .      [100%]
========================= 1 passed, 1 warning in 1.50s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_mirror.py .      [100%]
========================= 1 passed, 1 warning in 1.51s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

`test_settings_a_delta_copied_and_the_deployment_then_cleared_are_deleted_by_a_later_delta`: as its name says. Real path: M3's delta of the plugins, design-tools and radar-exa steps (scripts/workspaces/migrate_copy.py) through the store's real wiring over moto's tables, parameters and secrets, and the delete helpers (shared/plugin_configs.py delete_configs, shared/workspace_credentials.py) over moto; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (6 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by me on its commit (voc-mp-c's d4739c64c, voc-lead.md 13:xx), its breaks run again here on the freeze.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at dd2bfd2a0, tree 25d6973d), for its own evaluator, voc-eval3: train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
