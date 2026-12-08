---
item: 7.458.00
test: voc-datalake/lambda/api/test/test_users_category_access_member_sub.py::test_without_a_workspace_a_sub_is_not_taken_as_a_member
digest: 5b373d366d362d1dc7d514d9a82984000925241b6d0e1c638ee260eaebd42456
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-k/author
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

category_access's workspace editor: a workspace's admins set what each member sees there, from its Members page (the owner's (i)).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_users_category_access_member_sub.py::test_without_a_workspace_a_sub_is_not_taken_as_a_member
```

## Break

In `voc-datalake/lambda/api/users_handler.py`, `if workspace is not None and is_current_member(workspace.ws, name):` became `if workspace is None or is_current_member(workspace.ws, name):  # voc-eval3 break`. In my scratch tree at train 28's frozen sha (f8fa1920e, voc-mp-work's HEAD with voc-lead's four landing fixes staged, tree b769940a); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/api/users_handler.py b/voc-datalake/lambda/api/users_handler.py
index b3f4a75f8..f93568dd9 100644
--- a/voc-datalake/lambda/api/users_handler.py
+++ b/voc-datalake/lambda/api/users_handler.py
@@ -721,7 +721,7 @@ def _access_subject(workspace: WorkspaceScope | None, name: str) -> str:
     member (the Members page names a member by sub, the one it shows: a member row's email is a copy kept since they
     joined, and an address that changed or was reused could name another account); any other name, and every name
     without a workspace, resolves through the user pool (a username or an email alias), then must be a member there."""
-    if workspace is not None and is_current_member(workspace.ws, name):
+    if workspace is None or is_current_member(workspace.ws, name):  # voc-eval3 break
         return name
     sub = _user_sub(name)
     _require_member(workspace, sub)
```

## Red

The test file run on this break; its section, red at its own assertion:

```
___________ test_without_a_workspace_a_sub_is_not_taken_as_a_member ____________
voc-datalake/lambda/api/test/test_users_category_access_member_sub.py:88: in test_without_a_workspace_a_sub_is_not_taken_as_a_member
    cognito.admin_get_user.assert_called_once()
E   AssertionError: Expected 'admin_get_user' to have been called once. Called 0 times.

FAILED voc-datalake/lambda/api/test/test_users_category_access_member_sub.py::test_without_a_workspace_a_sub_is_not_taken_as_a_member
========================= 1 failed, 2 passed in 0.83s ==========================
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

voc-datalake/lambda/api/test/test_users_category_access_member_sub.py .  [100%]

============================== 1 passed in 0.54s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_users_category_access_member_sub.py .  [100%]

============================== 1 passed in 0.52s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_users_category_access_member_sub.py .  [100%]

============================== 1 passed in 0.54s ===============================
```

## Reasons

The deployment's route resolves every name through the user pool (a sub there is not a member's). Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 07:0x and 10:2x (12-08) lines and voc-eval's B2a in voc-lead.md) and run again here.
