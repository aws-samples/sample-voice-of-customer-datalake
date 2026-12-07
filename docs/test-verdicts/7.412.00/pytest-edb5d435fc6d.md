---
item: 7.412.00
test: voc-datalake/lambda/api/test/test_project_routes_workspace.py::test_an_edit_never_relinks_a_project_that_is_not_its_own[another-workspaces-project]
digest: 02a966715d26db085e5203a2176ca37c55f44fca130d0a6952672022376ccf8b
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-c/author
sha: 23b785e6769b320091ec979e1a95432daaa30db8
tree: a3dcd59f8fc127c7b397bccfd5841dc86d4ffbf6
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_project_routes_workspace.py::test_an_edit_never_relinks_a_project_that_is_not_its_own[another-workspaces-project]'
```

## Break

In `voc-datalake/lambda/shared/library_routes.py`, `_check_project(validated_text(body.get('project_id'), 'project_id', 128), context, caller)` became `validated_text(body.get('project_id'), 'project_id', 128)  # voc-eval3 break`. In my scratch tree at train 20's frozen sha (23b785e67) with the two staged landing fixes' files copied in from voc-mp-work's index (the tree above, a3dcd59f); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/library_routes.py b/voc-datalake/lambda/shared/library_routes.py
index c3ab26724..ea5ff56d4 100644
--- a/voc-datalake/lambda/shared/library_routes.py
+++ b/voc-datalake/lambda/shared/library_routes.py
@@ -386,7 +386,7 @@ def update_library_item(item_id: str):
     item = store.require_item(_table(), scope, item_id, consistent=True)
     body = json_object_body(app)
     if 'project_id' in body:
-        _check_project(validated_text(body.get('project_id'), 'project_id', 128), context, caller)
+        validated_text(body.get('project_id'), 'project_id', 128)  # voc-eval3 break
     return {'item': store.public_view(store.update_item(_table(), scope, item, body, _actor(caller)))}
 
 
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_ test_an_edit_never_relinks_a_project_that_is_not_its_own[another-workspaces-project] _
voc-datalake/lambda/api/test/test_project_routes_workspace.py:333: in test_an_edit_never_relinks_a_project_that_is_not_its_own
    assert nowhere[0] == 404, nowhere
E   AssertionError: (200, {'item': {'item_id': 'lib_20261207120000_330b4952', 'title': 'notes', 'slug': 'notes', 'source': '', ...}})
E   assert 200 == 404

FAILED voc-datalake/lambda/api/test/test_project_routes_workspace.py::test_an_edit_never_relinks_a_project_that_is_not_its_own[another-workspaces-project]
========================= 1 failed, 1 passed in 0.95s ==========================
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

============================== 1 passed in 0.82s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_project_routes_workspace.py .          [100%]

============================== 1 passed in 0.82s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_project_routes_workspace.py .          [100%]

============================== 1 passed in 0.82s ===============================
```

## Reasons

The edit's link is decided as the create's: the one 404, and the item as it was. This case: `another-workspaces-project`. Real path: the Documents Library's routes through the API's handler (shared/library_routes.py) over moto's tables, the projects' switch on or off as each case sets it; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's rebuilt commit and its carries (voc-eval3's lines in voc-lead.md, 12-06 14:35 to 12-07 06:59) and run again here.
