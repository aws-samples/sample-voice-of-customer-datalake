---
item: 7.456.00
test: voc-datalake/lambda/api/test/test_users_category_access_workspace.py::test_a_save_in_a_workspace_bumps_that_workspaces_config_version_only
digest: 5ffba47c6df3841c51aea29f988c8e2ab38a06486e27603fdd781460032e8f7d
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-k
sha: f8fa1920e872aa565bc8aa8138938853f5c78c25
tree: b769940adad37be8664bf7d749e78f6a89ff5747
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A person's category access is each workspace's own.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_users_category_access_workspace.py::test_a_save_in_a_workspace_bumps_that_workspaces_config_version_only
```

## Break

In `voc-datalake/lambda/api/users_handler.py`, `bump_config_version(_access_table(), workspace)` became `bump_config_version(_access_table(), None)  # voc-eval3 break`. In my scratch tree at train 28's frozen sha (f8fa1920e, voc-mp-work's HEAD with voc-lead's four landing fixes staged, tree b769940a); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/api/users_handler.py b/voc-datalake/lambda/api/users_handler.py
index b3f4a75f8..f44b48e1b 100644
--- a/voc-datalake/lambda/api/users_handler.py
+++ b/voc-datalake/lambda/api/users_handler.py
@@ -824,7 +824,7 @@ def put_user_category_access(username: str):
         logger.exception('Error saving category access')
         raise ServiceError('Failed to save category access') from exc
     # What this user's cached reads return depends on the grant (docs/caching.md): the workspace's own counter there.
-    bump_config_version(_access_table(), workspace)
+    bump_config_version(_access_table(), None)  # voc-eval3 break
     return _access_response(username, sub, row, config)
 
 
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_____ test_a_save_in_a_workspace_bumps_that_workspaces_config_version_only _____
voc-datalake/lambda/api/test/test_users_category_access_workspace.py:76: in test_a_save_in_a_workspace_bumps_that_workspaces_config_version_only
    assert 'Item' in world.get_item(Key=config_version_key(A))
E   AssertionError: assert 'Item' in {'ResponseMetadata': {'RequestId': 'f70OodPeDUsZVmhc0XMf9nnRNTWmZ36lPQPFytxBQuYrTNYr0PAl', 'HTTPStatusCode': 200, 'HTT...e, 08 Dec 2026 12:00:00 GMT', 'content-type': 'application/x-amz-json-1.0', 'status': '200', ...}, 'RetryAttempts': 0}}
E    +  where {'ResponseMetadata': {'RequestId': 'f70OodPeDUsZVmhc0XMf9nnRNTWmZ36lPQPFytxBQuYrTNYr0PAl', 'HTTPStatusCode': 200, 'HTT...e, 08 Dec 2026 12:00:00 GMT', 'content-type': 'application/x-amz-json-1.0', 'status': '200', ...}, 'RetryAttempts': 0}} = get_item(Key={'pk': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#METRIC#meta', 'sk': 'config_version'})
E    +    where get_item = dynamodb.Table(name='aggregates').get_item
E    +    and   {'pk': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#METRIC#meta', 'sk': 'config_version'} = <function config_version_key at 0xeeb3f40f52d0>(WorkspaceScope(ws='ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'))

FAILED voc-datalake/lambda/api/test/test_users_category_access_workspace.py::test_a_save_in_a_workspace_bumps_that_workspaces_config_version_only
========================= 1 failed, 20 passed in 7.38s =========================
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

voc-datalake/lambda/api/test/test_users_category_access_workspace.py .   [100%]

============================== 1 passed in 0.61s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_users_category_access_workspace.py .   [100%]

============================== 1 passed in 0.58s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_users_category_access_workspace.py .   [100%]

============================== 1 passed in 0.59s ===============================
```

## Reasons

Its cached reads hold the grant (docs/caching.md): a save in A invalidates A's, never the deployment's. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 07:0x and 10:2x (12-08) lines and voc-eval's B2a in voc-lead.md) and run again here.
