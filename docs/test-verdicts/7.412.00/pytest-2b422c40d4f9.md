---
item: 7.412.00
test: voc-datalake/lambda/api/test/test_project_routes_workspace.py::test_an_agent_links_no_project_of_the_person_it_acts_for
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_project_routes_workspace.py::test_an_agent_links_no_project_of_the_person_it_acts_for
```

## Break

In `voc-datalake/lambda/shared/library_routes.py`, `_check_project(new.project_id, context, caller)` became `pass  # voc-eval3 break`. In my scratch tree at train 18's frozen sha (a2c912d05) with the staged landing fix's nine files copied in from voc-mp-work's index (the tree above, 80f07eda); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/library_routes.py b/voc-datalake/lambda/shared/library_routes.py
index 45c90bd88..c4ce3316e 100644
--- a/voc-datalake/lambda/shared/library_routes.py
+++ b/voc-datalake/lambda/shared/library_routes.py
@@ -250,7 +250,7 @@ def create_library_item():
     scope = optional_scope(context)
     caller = _caller()
     new = store.validate_new_item(json_object_body(app))
-    _check_project(new.project_id, context, caller)
+    pass  # voc-eval3 break
     row = store.create_item(_table(), scope, new, _actor(caller))
     upload = LibraryObjects(scope).upload_url(str(row['item_id']), content_type=new.content_type, length=new.size)
     return _answer(201, {'item': store.public_view(row), 'upload': upload})
```

## Red

The test file run on this break; its section, red at its own assertion:

```
___________ test_an_agent_links_no_project_of_the_person_it_acts_for ___________
voc-datalake/lambda/api/test/test_project_routes_workspace.py:353: in test_an_agent_links_no_project_of_the_person_it_acts_for
    assert status == 404
E   assert 201 == 404

FAILED voc-datalake/lambda/api/test/test_project_routes_workspace.py::test_an_agent_links_no_project_of_the_person_it_acts_for
======================== 9 failed, 622 passed in 25.29s ========================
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

============================== 1 passed in 0.73s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_project_routes_workspace.py .          [100%]

============================== 1 passed in 0.73s ===============================
```

## Reasons

An agent acting for A's editor, who is on A's project: the one 404 before any read, and no item is made. Real path: the Documents Library's routes through the API's handler (shared/library_routes.py) over moto's tables, the projects' switch on or off as each case sets it; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (9 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's rebuilt commit and its carries (voc-eval3's lines in voc-lead.md, 12-06 14:35 to 12-07 06:59) and run again here.
