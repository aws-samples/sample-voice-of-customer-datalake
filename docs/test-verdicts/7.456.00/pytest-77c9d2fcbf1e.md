---
item: 7.456.00
test: voc-datalake/lambda/api/test/test_users_delete_category_access.py::test_a_users_delete_keeps_their_category_access_rows
digest: 39c8d02568accfb0536bc6c87a71d07461689c681d5cf50796f34f654305bc84
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-k
sha: e25cf6149
tree: c3c8540fc1306be5483958bff5eed7c0f6b85998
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
--- a/voc-datalake/lambda/api/users_handler.py
+++ b/voc-datalake/lambda/api/users_handler.py
@@ -624,6 +624,9 @@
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

```
collected 1 item
voc-datalake/lambda/api/test/test_users_delete_category_access.py F      [100%]
voc-datalake/lambda/api/test/test_users_delete_category_access.py:46: in test_a_users_delete_keeps_their_category_access_rows
E   AssertionError: assert {} == {'CATEGORY_AC...: ['returns']}
E     
E     Right contains 2 more items:
E     {'CATEGORY_ACCESS': ['billing'],
E      'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#CATEGORY_ACCESS': ['returns']}
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_users_delete_category_access.py::test_a_users_delete_keeps_their_category_access_rows
========================= 1 failed, 1 warning in 1.15s =========================
```

## Green

After `users_handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_users_delete_category_access.py .      [100%]
========================= 1 passed, 1 warning in 0.71s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_users_delete_category_access.py .      [100%]
========================= 1 passed, 1 warning in 0.78s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_users_delete_category_access.py .      [100%]
========================= 1 passed, 1 warning in 1.01s =========================
```

## Reasons

`test_a_users_delete_keeps_their_category_access_rows`: as its name says. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 07:0x and 10:2x (12-08) lines and voc-eval's B2a in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149, tree c3c8540f), for its own evaluator, voc-eval3: train 7.616.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
