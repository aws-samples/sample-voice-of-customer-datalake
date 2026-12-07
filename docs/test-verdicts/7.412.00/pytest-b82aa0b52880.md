---
item: 7.412.00
test: voc-datalake/lambda/api/test/test_project_routes_workspace.py::test_with_the_switch_off_a_workspace_library_still_links_no_project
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_project_routes_workspace.py::test_with_the_switch_off_a_workspace_library_still_links_no_project
```

## Break

In `voc-datalake/lambda/shared/library_routes.py`, `NOT_IN_A_WORKSPACE_CODE: Final = 'project_link_unavailable'` became `NOT_IN_A_WORKSPACE_CODE: Final = 'voc_eval3_wrong_code'`. In my scratch tree at train 18's frozen sha (a2c912d05) with the staged landing fix's nine files copied in from voc-mp-work's index (the tree above, 80f07eda); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/library_routes.py b/voc-datalake/lambda/shared/library_routes.py
index 45c90bd88..a243a9e8e 100644
--- a/voc-datalake/lambda/shared/library_routes.py
+++ b/voc-datalake/lambda/shared/library_routes.py
@@ -93,7 +93,7 @@ DELETE_REFUSED: Final = 'Only an admin or the person who uploaded it can delete
 #: A project link from a workspace's library while the projects' switch is off: a workspace holds no project yet.
 NOT_IN_A_WORKSPACE: Final = 'Linking a library item to a project is not available in a workspace yet.'
 #: Its code, which the Library page reads (never the words above).
-NOT_IN_A_WORKSPACE_CODE: Final = 'project_link_unavailable'
+NOT_IN_A_WORKSPACE_CODE: Final = 'voc_eval3_wrong_code'
 _SORTS: Final = ('newest', 'oldest', 'title', 'doc_date')
 _WORD: Final = re.compile(r'[\w-]{3,}', re.UNICODE)
 
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_____ test_with_the_switch_off_a_workspace_library_still_links_no_project ______
voc-datalake/lambda/api/test/test_project_routes_workspace.py:410: in test_with_the_switch_off_a_workspace_library_still_links_no_project
    assert (status, answer.get('code'), answer.get('error')) == (
E   AssertionError: assert (400, 'voc_ev...rkspace yet.') == (400, 'projec...rkspace yet.')
E     
E     At index 1 diff: 'voc_eval3_wrong_code' != 'project_link_unavailable'
E     Use -v to get more diff

FAILED voc-datalake/lambda/api/test/test_project_routes_workspace.py::test_with_the_switch_off_a_workspace_library_still_links_no_project
======================== 1 failed, 630 passed in 25.45s ========================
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

============================== 1 passed in 0.76s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_project_routes_workspace.py .          [100%]

============================== 1 passed in 0.77s ===============================
```

## Reasons

Every deployment today: a workspace holds no project of its own, so the link is refused by name, and the deployment's library links the deployment's project as before. The refusal carries its code, which the Library page reads (never its words). Real path: the Documents Library's routes through the API's handler (shared/library_routes.py) over moto's tables, the projects' switch on or off as each case sets it; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's rebuilt commit and its carries (voc-eval3's lines in voc-lead.md, 12-06 14:35 to 12-07 06:59) and run again here.
