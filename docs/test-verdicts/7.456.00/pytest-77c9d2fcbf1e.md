---
item: 7.456.00
test: voc-datalake/lambda/api/test/test_users_delete_category_access.py::test_a_users_delete_keeps_their_category_access_rows
digest: a29f3c35465d5a7135a2c375def57821261a23f89da35e3a912bc63f04c679d8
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

The test file run on this break; its section, red at its own assertion:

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

FAILED voc-datalake/lambda/api/test/test_users_delete_category_access.py::test_a_users_delete_keeps_their_category_access_rows
============================== 1 failed in 0.62s ===============================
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

voc-datalake/lambda/api/test/test_users_delete_category_access.py .      [100%]

============================== 1 passed in 0.54s ===============================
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

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_users_delete_category_access.py .      [100%]

============================== 1 passed in 0.53s ===============================
```

## Reasons

`test_a_users_delete_keeps_their_category_access_rows`: as its name says. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 07:0x and 10:2x (12-08) lines and voc-eval's B2a in voc-lead.md) and run again here.
