---
item: 7.408.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_projects.py::test_a_row_default_s_delete_could_not_reach_refuses_the_step[True-a-project]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migrate_copy_projects.py::test_a_row_default_s_delete_could_not_reach_refuses_the_step[True-a-project]'
```

## Break

In `voc-datalake/scripts/workspaces/migration_projects.py`, `raise Refused(VERIFICATION_FIXTURE if is_verification_fixture_project(project) else reason)` became `raise Refused('voc_eval3_wrong_reason')`. In my scratch tree at train 18's frozen sha (a2c912d05) with the staged landing fix's nine files copied in from voc-mp-work's index (the tree above, 80f07eda); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_projects.py b/voc-datalake/scripts/workspaces/migration_projects.py
index 2477fa222..6e4f8e896 100644
--- a/voc-datalake/scripts/workspaces/migration_projects.py
+++ b/voc-datalake/scripts/workspaces/migration_projects.py
@@ -193,7 +193,7 @@ def needs(item: Mapping[str, Any], found: Registries) -> Needs:
 def _unregistered_project(project: str, reason: str) -> None:
     """Refused for a row of a project the registry does not hold: a verification fixture's by its own reason
     (``verification_fixture_project``), any other by ``reason``."""
-    raise Refused(VERIFICATION_FIXTURE if is_verification_fixture_project(project) else reason)
+    raise Refused('voc_eval3_wrong_reason')
 
 
 def check_objects(item: Mapping[str, Any], *, follows_objects: bool = False) -> None:
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_ test_a_row_default_s_delete_could_not_reach_refuses_the_step[True-a-project] _
voc-datalake/lambda/shared/test/test_migrate_copy_projects.py:222: in test_a_row_default_s_delete_could_not_reach_refuses_the_step
    assert (report['status'], report.get('reason'), report.get('family')) == ('refused', reason, 'projects')
E   AssertionError: assert ('refused', '...', 'projects') == ('refused', '...', 'projects')
E     
E     At index 1 diff: 'voc_eval3_wrong_reason' != 'unregistered_partition'
E     Use -v to get more diff

FAILED voc-datalake/lambda/shared/test/test_migrate_copy_projects.py::test_a_row_default_s_delete_could_not_reach_refuses_the_step[True-a-project]
======================= 13 failed, 421 passed in 30.90s ========================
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

============================== 1 passed in 1.91s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_projects.py .          [100%]

============================== 1 passed in 1.87s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_projects.py .          [100%]

============================== 1 passed in 2.06s ===============================
```

## Reasons

`test_a_row_default_s_delete_could_not_reach_refuses_the_step`: as its name says. This case: `True-a-project`. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (13 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's rebuilt commit and its carries (voc-eval3's lines in voc-lead.md, 12-06 14:35 to 12-07 06:59) and run again here.
