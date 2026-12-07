---
item: 7.412.00
test: voc-datalake/lambda/api/test/test_project_routes_workspace.py::test_an_edit_never_relinks_a_project_that_is_not_its_own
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_project_routes_workspace.py::test_an_edit_never_relinks_a_project_that_is_not_its_own
```

## Break

In `voc-datalake/lambda/shared/library_routes.py`, `_check_project(validated_text(body.get('project_id'), 'project_id', 128), context, caller)` became `validated_text(body.get('project_id'), 'project_id', 128)  # voc-eval3 break`. In my scratch tree at train 18's frozen sha (a2c912d05) with the staged landing fix's nine files copied in from voc-mp-work's index (the tree above, 80f07eda); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/library_routes.py b/voc-datalake/lambda/shared/library_routes.py
index 45c90bd88..f7b17c447 100644
--- a/voc-datalake/lambda/shared/library_routes.py
+++ b/voc-datalake/lambda/shared/library_routes.py
@@ -384,7 +384,7 @@ def update_library_item(item_id: str):
     item = store.require_item(_table(), scope, item_id, consistent=True)
     body = json_object_body(app)
     if 'project_id' in body:
-        _check_project(validated_text(body.get('project_id'), 'project_id', 128), context, caller)
+        validated_text(body.get('project_id'), 'project_id', 128)  # voc-eval3 break
     return {'item': store.public_view(store.update_item(_table(), scope, item, body, _actor(caller)))}
 
 
```

## Red

The test file run on this break; the registered name runs all its cases, and this one, `a-project-nowhere`, is red at its own assertion:

```
_ test_an_edit_never_relinks_a_project_that_is_not_its_own[a-project-nowhere] __
voc-datalake/lambda/api/test/test_project_routes_workspace.py:330: in test_an_edit_never_relinks_a_project_that_is_not_its_own
    assert nowhere[0] == 404, nowhere
E   AssertionError: (200, {'item': {'item_id': 'lib_20261207120002_816eddbf', 'title': 'notes', 'slug': 'notes', 'source': '', ...}})
E   assert 200 == 404

FAILED voc-datalake/lambda/api/test/test_project_routes_workspace.py::test_an_edit_never_relinks_a_project_that_is_not_its_own[a-project-nowhere]
======================== 6 failed, 625 passed in 25.37s ========================
```

## Green

Three runs of the command above after restoring the file (`cmp` equal to the evaluated copy), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 4 items

voc-datalake/lambda/api/test/test_project_routes_workspace.py ....       [100%]

============================== 4 passed in 1.13s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 4 items

voc-datalake/lambda/api/test/test_project_routes_workspace.py ....       [100%]

============================== 4 passed in 1.10s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 4 items

voc-datalake/lambda/api/test/test_project_routes_workspace.py ....       [100%]

============================== 4 passed in 1.08s ===============================
```

## Reasons

The edit's link is decided as the create's: the one 404, and the item as it was. Real path: the Documents Library's routes through the API's handler (shared/library_routes.py) over moto's tables, the projects' switch on or off as each case sets it; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (6 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's rebuilt commit and its carries (voc-eval3's lines in voc-lead.md, 12-06 14:35 to 12-07 06:59) and run again here.
