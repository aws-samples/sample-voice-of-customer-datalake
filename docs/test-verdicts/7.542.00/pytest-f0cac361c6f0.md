---
item: 7.542.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_delta_mirror.py::test_settings_a_delta_copied_and_the_deployment_then_cleared_are_deleted_by_a_later_delta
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

The recorded break replayed on this tree; the test red at its own assertion:

```
_ test_settings_a_delta_copied_and_the_deployment_then_cleared_are_deleted_by_a_later_delta _
voc-datalake/lambda/shared/test/test_migrate_copy_delta_mirror.py:109: in test_settings_a_delta_copied_and_the_deployment_then_cleared_are_deleted_by_a_later_delta
    assert plugins._parameter(without_github, 'github_issues') is None
E   AssertionError: assert {'token': 'example-token-0123', 'webhook_secret': 'example-webhook-secret'} is None
E    +  where {'token': 'example-token-0123', 'webhook_secret': 'example-webhook-secret'} = <function _parameter at 0xe62046240d50>(namespace(store=Store(default_holder=<function store_for.<locals>.<lambda> at 0xe6204726e350>, meta=<function store_fo...voc-workspaces'), aggregates=dynamodb.Table(name='voc-aggregates'), ssm=<botocore.client.SSM object at 0xe620420b5a90>), 'github_issues')
E    +    where <function _parameter at 0xe62046240d50> = plugins._parameter
---------------------------- Captured stdout setup -----------------------------
{"level":"INFO","location":"create_default:195","message":"Default created for the migration","timestamp":"2026-12-11 12:00:00,609+0000","service":"test-shared","workspace_id":"ws_01M9JFJY2XHW9Q6XHRQ65J582Z"}
------------------------------ Captured log setup ------------------------------
INFO     test-shared:platform_workspaces.py:195 Default created for the migration
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_delta_mirror.py::test_settings_a_delta_copied_and_the_deployment_then_cleared_are_deleted_by_a_later_delta
============================== 1 failed in 1.34s ===============================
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

============================== 1 passed in 1.41s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_delta_mirror.py .      [100%]

============================== 1 passed in 1.32s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_delta_mirror.py .      [100%]

============================== 1 passed in 1.29s ===============================
```

## Reasons

`test_settings_a_delta_copied_and_the_deployment_then_cleared_are_deleted_by_a_later_delta`: as its name says. Real path: M3's delta of the plugins, design-tools and radar-exa steps (scripts/workspaces/migrate_copy.py) through the store's real wiring over moto's tables, parameters and secrets, and the delete helpers (shared/plugin_configs.py delete_configs, shared/workspace_credentials.py) over moto; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (6 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by me on its commit (voc-mp-c's d4739c64c, voc-lead.md 13:xx), its breaks run again here on the freeze.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
