---
item: 7.412.00
test: voc-datalake/lambda/api/test/test_project_routes_workspace.py::test_a_workspace_library_links_and_relinks_one_of_its_own_projects
digest: c402e0c7352fc0cfa0c064b0cc81c9113449090ec10550b8342d711d37737293
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-c/author
sha: a2c912d0554c7f5fe37f77345fa5c3a9979cb2fa
tree: 80f07eda920e787a1b18f19533501e48bfb1c330
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The voc-projects wave's P5, a blocker of the flip: the Documents Library links a workspace's own projects once the projects' switch is on.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_project_routes_workspace.py::test_a_workspace_library_links_and_relinks_one_of_its_own_projects
```

## Break

In `voc-datalake/lambda/shared/library_routes.py`, `if not project_id:` became `if not project_id and False:  # voc-eval3 break`. In my scratch tree at train 18's frozen sha (a2c912d05) with the staged landing fix's nine files copied in from voc-mp-work's index (the tree above, 80f07eda); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/library_routes.py b/voc-datalake/lambda/shared/library_routes.py
index 45c90bd88..f71c5ffd5 100644
--- a/voc-datalake/lambda/shared/library_routes.py
+++ b/voc-datalake/lambda/shared/library_routes.py
@@ -151,7 +151,7 @@ def _check_project(project_id: str, context: WorkspaceContext | None, caller: Ca
       ``project_scope`` makes); another workspace's project, the deployment's, a deleted one or none is the one 404.
       Outside a workspace the projects API's 409 (``WORKSPACE_REQUIRED``): the deployment holds no project then.
     """
-    if not project_id:
+    if not project_id and False:  # voc-eval3 break
         return
     if project_request_scope.RESOLVE and context is None:
         raise ConflictError(project_request_scope.WORKSPACE_REQUIRED,
```

## Red

The test file run on this break; its section, red at its own assertion:

```
______ test_a_workspace_library_links_and_relinks_one_of_its_own_projects ______
voc-datalake/lambda/api/test/test_project_routes_workspace.py:302: in test_a_workspace_library_links_and_relinks_one_of_its_own_projects
    item_id = _unlinked(library, ED)
              ^^^^^^^^^^^^^^^^^^^^^^
voc-datalake/lambda/api/test/test_project_routes_workspace.py:292: in _unlinked
    assert status == 201, answer
E   AssertionError: {'success': False, 'error': 'Project not found'}
E   assert 404 == 201

FAILED voc-datalake/lambda/api/test/test_project_routes_workspace.py::test_a_workspace_library_links_and_relinks_one_of_its_own_projects
======================== 8 failed, 623 passed in 25.41s ========================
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

voc-datalake/lambda/api/test/test_project_routes_workspace.py .          [100%]

============================== 1 passed in 0.93s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_project_routes_workspace.py .          [100%]

============================== 1 passed in 0.79s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_project_routes_workspace.py .          [100%]

============================== 1 passed in 0.80s ===============================
```

## Reasons

With the switch on, A's library links A's project, on a create and on an edit, decided from the caller's membership as the project routes decide it, and the link is stored; B's library links B's, alike. Real path: the Documents Library's routes through the API's handler (shared/library_routes.py) over moto's tables, the projects' switch on or off as each case sets it; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (8 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's rebuilt commit and its carries (voc-eval3's lines in voc-lead.md, 12-06 14:35 to 12-07 06:59) and run again here.
