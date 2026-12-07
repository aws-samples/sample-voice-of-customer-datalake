---
item: 7.412.00
test: voc-datalake/lambda/api/test/test_project_routes_workspace.py::test_with_the_switch_on_a_link_naming_no_workspace_is_the_projects_apis_409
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_project_routes_workspace.py::test_with_the_switch_on_a_link_naming_no_workspace_is_the_projects_apis_409
```

## Break

In `voc-datalake/lambda/shared/library_routes.py`, `if project_request_scope.RESOLVE and context is None:` became `if project_request_scope.RESOLVE and context is None and False:  # voc-eval3 break`. In my scratch tree at train 18's frozen sha (a2c912d05) with the staged landing fix's nine files copied in from voc-mp-work's index (the tree above, 80f07eda); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/library_routes.py b/voc-datalake/lambda/shared/library_routes.py
index 45c90bd88..753e26bb5 100644
--- a/voc-datalake/lambda/shared/library_routes.py
+++ b/voc-datalake/lambda/shared/library_routes.py
@@ -153,7 +153,7 @@ def _check_project(project_id: str, context: WorkspaceContext | None, caller: Ca
     """
     if not project_id:
         return
-    if project_request_scope.RESOLVE and context is None:
+    if project_request_scope.RESOLVE and context is None and False:  # voc-eval3 break
         raise ConflictError(project_request_scope.WORKSPACE_REQUIRED,
                             code=project_request_scope.WORKSPACE_REQUIRED_CODE)
     if not project_request_scope.RESOLVE and context is not None:
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_ test_with_the_switch_on_a_link_naming_no_workspace_is_the_projects_apis_409 __
voc-datalake/lambda/api/test/test_project_routes_workspace.py:396: in test_with_the_switch_on_a_link_naming_no_workspace_is_the_projects_apis_409
    assert (status, answer.get('code'), answer.get('error')) == (
E   AssertionError: assert (201, None, None) == (409, 'worksp...space first.')
E     
E     At index 0 diff: 201 != 409
E     Use -v to get more diff

FAILED voc-datalake/lambda/api/test/test_project_routes_workspace.py::test_with_the_switch_on_a_link_naming_no_workspace_is_the_projects_apis_409
======================== 1 failed, 630 passed in 26.43s ========================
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

============================== 1 passed in 0.71s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_project_routes_workspace.py .          [100%]

============================== 1 passed in 0.69s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_project_routes_workspace.py .          [100%]

============================== 1 passed in 0.68s ===============================
```

## Reasons

The deployment holds no project once the switch is on: a link from the library outside a workspace gets the projects API's own 409, and no item is made in the deployment's library. Real path: the Documents Library's routes through the API's handler (shared/library_routes.py) over moto's tables, the projects' switch on or off as each case sets it; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's rebuilt commit and its carries (voc-eval3's lines in voc-lead.md, 12-06 14:35 to 12-07 06:59) and run again here.
