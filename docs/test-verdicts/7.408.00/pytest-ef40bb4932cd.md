---
item: 7.408.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_projects.py::test_a_projects_links_move_with_its_registry_even_before_the_projects_step
digest: 7607bf918a6c693a3336471de6e813326e808fd17a4346ce3ad5e562badc1202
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

3h-M2's copy of the projects (the voc-projects wave, P1): each project's rows, its document versions, its comment threads and the two registries into default, and a project's links in voc-participant…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_projects.py::test_a_projects_links_move_with_its_registry_even_before_the_projects_step
```

## Break

In `voc-datalake/scripts/workspaces/migration_projects.py`, `return True` became `return False`. In my scratch tree at train 18's frozen sha (a2c912d05) with the staged landing fix's nine files copied in from voc-mp-work's index (the tree above, 80f07eda); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_projects.py b/voc-datalake/scripts/workspaces/migration_projects.py
index 2477fa222..136e59a07 100644
--- a/voc-datalake/scripts/workspaces/migration_projects.py
+++ b/voc-datalake/scripts/workspaces/migration_projects.py
@@ -336,7 +336,7 @@ def register_project(copy: Mapping[str, Any], project: str, ws: str, at: str, wr
     anything was written. Refused (``claimed_elsewhere``) when the claim names another workspace, (``registry_differs``)
     when default's key holds another row; both are put together when neither exists, else what is missing alone."""
     if writes.put_together(copy, project, at):
-        return True
+        return False
     claim = writes.claim_of(project)
     if claim is not None and claim != ws:
         raise Refused(CLAIMED_ELSEWHERE)
```

## Red

The test file run on this break; its section, red at its own assertion:

```
__ test_a_projects_links_move_with_its_registry_even_before_the_projects_step __
voc-datalake/lambda/shared/test/test_migrate_copy_projects.py:279: in test_a_projects_links_move_with_its_registry_even_before_the_projects_step
    assert report['families']['projects'] == {'read': 1, 'copied': 1, 'already': 0, 'changed': 0,
E   AssertionError: assert {'read': 1, '...nged': 0, ...} == {'read': 1, '...nged': 0, ...}
E     
E     Omitting 4 identical items, use -vv to show
E     Differing items:
E     {'listed_already': 1} != {'listed_already': 0}
E     {'listed': 0} != {'listed': 1}
E     Use -v to get more diff

FAILED voc-datalake/lambda/shared/test/test_migrate_copy_projects.py::test_a_projects_links_move_with_its_registry_even_before_the_projects_step
======================== 3 failed, 431 passed in 26.17s ========================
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

voc-datalake/lambda/shared/test/test_migrate_copy_projects.py .          [100%]

============================== 1 passed in 0.84s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_projects.py .          [100%]

============================== 1 passed in 0.89s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_projects.py .          [100%]

============================== 1 passed in 0.80s ===============================
```

## Reasons

`test_a_projects_links_move_with_its_registry_even_before_the_projects_step`: as its name says. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (3 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's rebuilt commit and its carries (voc-eval3's lines in voc-lead.md, 12-06 14:35 to 12-07 06:59) and run again here.
