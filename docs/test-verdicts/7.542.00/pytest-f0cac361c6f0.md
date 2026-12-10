---
item: 7.542.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_delta_mirror.py::test_settings_a_delta_copied_and_the_deployment_then_cleared_are_deleted_by_a_later_delta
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

The test file run on this break; its section, red at its own assertion:

```
_ test_settings_a_delta_copied_and_the_deployment_then_cleared_are_deleted_by_a_later_delta _
voc-datalake/lambda/shared/test/test_migrate_copy_delta_mirror.py:109: in test_settings_a_delta_copied_and_the_deployment_then_cleared_are_deleted_by_a_later_delta
    assert plugins._parameter(without_github, 'github_issues') is None
E   AssertionError: assert {'token': 'example-token-0123', 'webhook_secret': 'example-webhook-secret'} is None
E    +  where {'token': 'example-token-0123', 'webhook_secret': 'example-webhook-secret'} = <function _parameter at 0xe3b79d23c930>(namespace(store=Store(default_holder=<function store_for.<locals>.<lambda> at 0xe3b791cd92d0>, meta=<function store_fo...voc-workspaces'), aggregates=dynamodb.Table(name='voc-aggregates'), ssm=<botocore.client.SSM object at 0xe3b7918a9010>), 'github_issues')
E    +    where <function _parameter at 0xe3b79d23c930> = plugins._parameter

FAILED voc-datalake/lambda/shared/test/test_migrate_copy_delta_mirror.py::test_settings_a_delta_copied_and_the_deployment_then_cleared_are_deleted_by_a_later_delta
========================= 6 failed, 26 passed in 9.76s =========================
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

============================== 1 passed in 1.26s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_delta_mirror.py .      [100%]

============================== 1 passed in 1.22s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_delta_mirror.py .      [100%]

============================== 1 passed in 1.20s ===============================
```

## Reasons

`test_settings_a_delta_copied_and_the_deployment_then_cleared_are_deleted_by_a_later_delta`: as its name says. Real path: M3's delta of the plugins, design-tools and radar-exa steps (scripts/workspaces/migrate_copy.py) through the store's real wiring over moto's tables, parameters and secrets, and the delete helpers (shared/plugin_configs.py delete_configs, shared/workspace_credentials.py) over moto; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (6 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by me on its commit (voc-mp-c's d4739c64c, voc-lead.md 13:xx), its breaks run again here on the freeze.
