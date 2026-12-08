---
item: 7.456.00
test: voc-datalake/lambda/api/test/test_users_category_access_workspace.py::test_a_person_who_is_not_a_member_of_the_workspace_is_the_one_404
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_users_category_access_workspace.py::test_a_person_who_is_not_a_member_of_the_workspace_is_the_one_404
```

## Break

In `voc-datalake/lambda/api/users_handler.py`, `if workspace is not None and not is_current_member(workspace.ws, sub):` became `if False:  # voc-eval3 break`. In my scratch tree at train 28's frozen sha (f8fa1920e, voc-mp-work's HEAD with voc-lead's four landing fixes staged, tree b769940a); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/api/users_handler.py b/voc-datalake/lambda/api/users_handler.py
index b3f4a75f8..0b4ddd2d1 100644
--- a/voc-datalake/lambda/api/users_handler.py
+++ b/voc-datalake/lambda/api/users_handler.py
@@ -730,7 +730,7 @@ def _access_subject(workspace: WorkspaceScope | None, name: str) -> str:
 
 def _require_member(workspace: WorkspaceScope | None, sub: str) -> None:
     """A workspace's admin sets access only for one of its members (the one 404 for anyone else)."""
-    if workspace is not None and not is_current_member(workspace.ws, sub):
+    if False:  # voc-eval3 break
         raise NotFoundError(USER_NOT_FOUND)
 
 
```

## Red

The test file run on this break; its section, red at its own assertion:

```
______ test_a_person_who_is_not_a_member_of_the_workspace_is_the_one_404 _______
voc-datalake/lambda/api/test/test_users_category_access_workspace.py:116: in test_a_person_who_is_not_a_member_of_the_workspace_is_the_one_404
    assert status == 404
E   assert 200 == 404

FAILED voc-datalake/lambda/api/test/test_users_category_access_workspace.py::test_a_person_who_is_not_a_member_of_the_workspace_is_the_one_404
========================= 1 failed, 20 passed in 7.15s =========================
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

============================== 1 passed in 0.54s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_users_category_access_workspace.py .   [100%]

============================== 1 passed in 0.54s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_users_category_access_workspace.py .   [100%]

============================== 1 passed in 0.54s ===============================
```

## Reasons

`test_a_person_who_is_not_a_member_of_the_workspace_is_the_one_404`: as its name says. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 07:0x and 10:2x (12-08) lines and voc-eval's B2a in voc-lead.md) and run again here.
