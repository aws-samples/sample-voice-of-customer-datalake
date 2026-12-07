---
item: 7.409.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_projects.py::test_a_link_naming_an_object_refuses_as_no_copy_of_its_is_made[an-avatar]
digest: e517536b12a4127b08a427c8c26782f522c8f123ef6f34f12c95cb4f5461ba8f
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

3h-M2's copy of the projects' objects (the voc-projects wave, P2): each object a project's rows name is copied under default's ws/{d}/ prefix before the row, and the row rewritten to name the copy, e…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migrate_copy_projects.py::test_a_link_naming_an_object_refuses_as_no_copy_of_its_is_made[an-avatar]'
```

## Break

In `voc-datalake/scripts/workspaces/migration_projects.py`, `raise Refused(OBJECT_NOT_MOVED)` became `pass  # voc-eval3 break`. In my scratch tree at train 18's frozen sha (a2c912d05) with the staged landing fix's nine files copied in from voc-mp-work's index (the tree above, 80f07eda); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_projects.py b/voc-datalake/scripts/workspaces/migration_projects.py
index 2477fa222..313c5a71e 100644
--- a/voc-datalake/scripts/workspaces/migration_projects.py
+++ b/voc-datalake/scripts/workspaces/migration_projects.py
@@ -206,7 +206,7 @@ def check_objects(item: Mapping[str, Any], *, follows_objects: bool = False) ->
     comment, a version's body) is never read for a URI: an attribute is judged by its name."""
     if not follows_objects:
         if _names_an_object(item, OBJECT_WALK_DEPTH) or any(item.get(name) for name in objects.dropped_attributes(item)):
-            raise Refused(OBJECT_NOT_MOVED)
+            pass  # voc-eval3 break
         return
     top = {name: value for name, value in item.items()
            if name not in (*OBJECT_ATTRIBUTES, *objects.dropped_attributes(item))}
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
__ test_a_link_naming_an_object_refuses_as_no_copy_of_its_is_made[an-avatar] ___
voc-datalake/lambda/shared/test/test_migrate_copy_projects.py:318: in test_a_link_naming_an_object_refuses_as_no_copy_of_its_is_made
    assert (report['status'], report['reason']) == ('refused', 'object_not_moved')
                              ^^^^^^^^^^^^^^^^
E   KeyError: 'reason'
---------------------------- Captured stdout setup -----------------------------
{"level":"INFO","location":"create_default:191","message":"Default created for the migration","timestamp":"2026-12-07 12:00:00,563+0000","service":"test-shared","workspace_id":"ws_01M986021E4F7AWXAE7DM9GCTH"}
------------------------------ Captured log setup ------------------------------
INFO     test-shared:platform_workspaces.py:191 Default created for the migration
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_projects.py::test_a_link_naming_an_object_refuses_as_no_copy_of_its_is_made[an-avatar]
============================== 1 failed in 0.85s ===============================
```

## Green

Three runs after restoring (`cmp` equal), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_projects.py .          [100%]

============================== 1 passed in 0.83s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_projects.py .          [100%]

============================== 1 passed in 0.81s ===============================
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

``project_links`` copies no objects (migrate_copy.py ``ROW_OBJECT_STEPS``): a row of it naming one is refused, never copied naming a copy nobody made. This case: `an-avatar`. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (3 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's rebuilt commit and its carries (voc-eval3's lines in voc-lead.md, 12-06 14:35 to 12-07 06:59) and run again here.
- **Re-recorded** by voc-eval3/1: train 20's frozen sha (23b785e67) with its two staged landing fixes (tree a3dcd59f): the entry moved with 7.421.00's and the fixes' edits; the verdict's own break replayed (the step's report the opposite outcome, red on the test's own assert line) The Break above is the recorded one, replayed; the Red and Green above are this run's.
