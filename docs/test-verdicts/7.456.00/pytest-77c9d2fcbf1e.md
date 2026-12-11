---
item: 7.456.00
test: voc-datalake/lambda/api/test/test_users_delete_category_access.py::test_a_users_delete_keeps_their_category_access_rows
digest: fd7425d6a2d0399e0fdd06391bc8d2da49d8b0aea6028afe5cd53d0ac91936c0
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_users_delete_category_access.py::test_a_users_delete_keeps_their_category_access_rows
```

## Break

In `voc-datalake/lambda/api/users_handler.py`, `(nothing)` became `for row in _access_table().scan()['Items']:  # voc-eval3 break: the delete takes the access rows; if str(row['pk']).endswith('CATEGORY_ACCESS'):; _access_table().delete_item(Key={'pk': row['pk'], 'sk': row['sk']})`. In my scratch tree at train 28's frozen sha (f8fa1920e, voc-mp-work's HEAD with voc-lead's four landing fixes staged, tree b769940a); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/api/users_handler.py b/voc-datalake/lambda/api/users_handler.py
index b3f4a75f8..d58136542 100644
--- a/voc-datalake/lambda/api/users_handler.py
+++ b/voc-datalake/lambda/api/users_handler.py
@@ -624,6 +624,9 @@ def delete_user(username: str):
     if platform_admin_target:
         _audit_platform_admin(username, PLATFORM_ADMIN_REVOKE, 'delete', FAILED_DELETE_USER)
     _remove_workspace_memberships(removal)
+    for row in _access_table().scan()['Items']:  # voc-eval3 break: the delete takes the access rows
+        if str(row['pk']).endswith('CATEGORY_ACCESS'):
+            _access_table().delete_item(Key={'pk': row['pk'], 'sk': row['sk']})
     # The person's category access rows are kept (TENETS.md D2: access rules are kept; a row holds a sub and names, no
     # email): a workspace's go with its hard delete.
     return _run_user_action(cognito.admin_delete_user, username, failure, FAILED_DELETE_USER, 'User deleted')
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_____________ test_a_users_delete_keeps_their_category_access_rows _____________
voc-datalake/lambda/api/test/test_users_delete_category_access.py:46: in test_a_users_delete_keeps_their_category_access_rows
    assert rows == {'CATEGORY_ACCESS': ['billing'], f'WS#{WS}#CATEGORY_ACCESS': ['returns']}
E   AssertionError: assert {} == {'CATEGORY_AC...: ['returns']}
E     
E     Right contains 2 more items:
E     {'CATEGORY_ACCESS': ['billing'],
E      'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#CATEGORY_ACCESS': ['returns']}
E     Use -v to get more diff
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"remove_user_memberships:712","message":"Removed a deleted user from their workspaces","timestamp":"2026-12-11 12:00:00,508+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='262845249542128'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='262845249542464'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='262845249542800'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='262845249543136'>","count":1,"workspace_id":"UNATTRIBUTED"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-11 12:00:00,513+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='262845249542128'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='262845249542800'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='262845249543136'>","cpu_ms":13.6,"wall_ms":13.6,"cpu_pct_of_allocation":691.0,"workspace_id":"UNATTRIBUTED"}
{"_aws":{"Timestamp":1796990400513,"CloudWatchMetrics":[{"Namespace":"VoC","Dimensions":[["function_name","service"]],"Metrics":[{"Name":"ColdStart","Unit":"Count"}]}]},"function_name":"<MagicMock name='mock.lambda_context.function_name' id='262845249542128'>","service":"test-voc-api","ColdStart":[1.0]}
------------------------------ Captured log call -------------------------------
INFO     test-voc-api:workspace_members.py:712 Removed a deleted user from their workspaces
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_users_delete_category_access.py::test_a_users_delete_keeps_their_category_access_rows
============================== 1 failed in 0.66s ===============================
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

voc-datalake/lambda/api/test/test_users_delete_category_access.py .      [100%]

============================== 1 passed in 0.56s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_users_delete_category_access.py .      [100%]

============================== 1 passed in 0.57s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_users_delete_category_access.py .      [100%]

============================== 1 passed in 0.54s ===============================
```

## Reasons

`test_a_users_delete_keeps_their_category_access_rows`: as its name says. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 07:0x and 10:2x (12-08) lines and voc-eval's B2a in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
