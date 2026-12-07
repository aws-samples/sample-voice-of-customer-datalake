---
item: 7.412.00
test: voc-datalake/lambda/api/test/test_project_routes_workspace.py::test_defaults_library_links_a_project_the_migration_copied_under_its_own_id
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_project_routes_workspace.py::test_defaults_library_links_a_project_the_migration_copied_under_its_own_id
```

## Break

In `voc-datalake/lambda/shared/library_routes.py`, `workspace=scope, membership=None if context is None else membership_of(context))` became `workspace=scope, membership=None)`. In my scratch tree at train 18's frozen sha (a2c912d05) with the staged landing fix's nine files copied in from voc-mp-work's index (the tree above, 80f07eda); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/library_routes.py b/voc-datalake/lambda/shared/library_routes.py
index 45c90bd88..5032680af 100644
--- a/voc-datalake/lambda/shared/library_routes.py
+++ b/voc-datalake/lambda/shared/library_routes.py
@@ -160,7 +160,7 @@ def _check_project(project_id: str, context: WorkspaceContext | None, caller: Ca
         raise ValidationError(NOT_IN_A_WORKSPACE, code=NOT_IN_A_WORKSPACE_CODE)
     scope = optional_scope(context)
     require_project_level(lambda: read_gate_meta(_table(), project_id, workspace=scope), caller, LEVEL_VIEW,
-                          workspace=scope, membership=None if context is None else membership_of(context))
+                          workspace=scope, membership=None)
 
 
 # ── The list and the composer's suggestions ─────────────────────────────────────────────────────────────────────
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_ test_defaults_library_links_a_project_the_migration_copied_under_its_own_id __
voc-datalake/lambda/api/test/test_project_routes_workspace.py:385: in test_defaults_library_links_a_project_the_migration_copied_under_its_own_id
    assert (status, answer.get('item', {}).get('project_id')) == (201, P_DEP), answer
E   AssertionError: {'error': 'Internal server error', 'message': 'An unexpected error occurred.'}
E   assert (500, None) == (201, 'proj_2...000_dddd3333')
E     
E     At index 0 diff: 500 != 201
E     Use -v to get more diff

FAILED voc-datalake/lambda/api/test/test_project_routes_workspace.py::test_defaults_library_links_a_project_the_migration_copied_under_its_own_id
======================= 14 failed, 617 passed in 25.12s ========================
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

============================== 1 passed in 0.75s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_project_routes_workspace.py .          [100%]

============================== 1 passed in 0.74s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_project_routes_workspace.py .          [100%]

============================== 1 passed in 0.74s ===============================
```

## Reasons

M2 copies the deployment's projects into default under the same ids (migrate_copy.py ``projects``): after the flip default's library links each by that id, as its members link it today outside a workspace. Real path: the Documents Library's routes through the API's handler (shared/library_routes.py) over moto's tables, the projects' switch on or off as each case sets it; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (14 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's rebuilt commit and its carries (voc-eval3's lines in voc-lead.md, 12-06 14:35 to 12-07 06:59) and run again here.
