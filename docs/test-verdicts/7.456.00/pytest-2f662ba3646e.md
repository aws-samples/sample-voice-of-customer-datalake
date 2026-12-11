---
item: 7.456.00
test: voc-datalake/lambda/api/test/test_users_category_access_workspace.py::test_a_save_in_a_workspace_bumps_that_workspaces_config_version_only
digest: 02611d904c9fd26fc120f5942ef3bfd7d624fbfffdb8a093643bab3acd0b8b25
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-k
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

The recorded break replayed on this tree; the test red at its own assertion:

```
_____ test_a_save_in_a_workspace_bumps_that_workspaces_config_version_only _____
voc-datalake/lambda/api/test/test_users_category_access_workspace.py:76: in test_a_save_in_a_workspace_bumps_that_workspaces_config_version_only
    assert 'Item' in world.get_item(Key=config_version_key(A))
E   AssertionError: assert 'Item' in {'ResponseMetadata': {'RequestId': 'vF5hsOiTelwxEQrapkNNmPbh6LT5HQlf3gBtSwD2f9YQTta0lqmC', 'HTTPStatusCode': 200, 'HTT...i, 11 Dec 2026 12:00:00 GMT', 'content-type': 'application/x-amz-json-1.0', 'status': '200', ...}, 'RetryAttempts': 0}}
E    +  where {'ResponseMetadata': {'RequestId': 'vF5hsOiTelwxEQrapkNNmPbh6LT5HQlf3gBtSwD2f9YQTta0lqmC', 'HTTPStatusCode': 200, 'HTT...i, 11 Dec 2026 12:00:00 GMT', 'content-type': 'application/x-amz-json-1.0', 'status': '200', ...}, 'RetryAttempts': 0}} = get_item(Key={'pk': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#METRIC#meta', 'sk': 'config_version'})
E    +    where get_item = dynamodb.Table(name='aggregates').get_item
E    +    and   {'pk': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#METRIC#meta', 'sk': 'config_version'} = <function config_version_key at 0xfd57cc06e2a0>(WorkspaceScope(ws='ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'))
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-11 12:00:00,496+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='278553466539712'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='278553466540384'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='278553466540720'>","cpu_ms":14.3,"wall_ms":14.3,"cpu_pct_of_allocation":691.0,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"_aws":{"Timestamp":1796990400497,"CloudWatchMetrics":[{"Namespace":"VoC","Dimensions":[["function_name","service"]],"Metrics":[{"Name":"ColdStart","Unit":"Count"}]}]},"function_name":"<MagicMock name='mock.lambda_context.function_name' id='278553466539712'>","service":"test-voc-api","ColdStart":[1.0]}
------------------------------ Captured log call -------------------------------
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_users_category_access_workspace.py::test_a_save_in_a_workspace_bumps_that_workspaces_config_version_only
============================== 1 failed in 0.64s ===============================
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

============================== 1 passed in 0.60s ===============================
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
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
