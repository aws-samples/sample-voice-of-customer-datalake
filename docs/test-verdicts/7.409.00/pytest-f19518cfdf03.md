---
item: 7.409.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_projects.py::test_a_link_naming_an_object_refuses_as_no_copy_of_its_is_made[an-avatar]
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

The test file run on this break; its section, red at its own assertion:

```
__ test_a_link_naming_an_object_refuses_as_no_copy_of_its_is_made[an-avatar] ___
voc-datalake/lambda/shared/test/test_migrate_copy_projects.py:299: in test_a_link_naming_an_object_refuses_as_no_copy_of_its_is_made
    assert (report['status'], report['reason']) == ('refused', 'object_not_moved')
                              ^^^^^^^^^^^^^^^^
E   KeyError: 'reason'

FAILED voc-datalake/lambda/shared/test/test_migrate_copy_projects.py::test_a_link_naming_an_object_refuses_as_no_copy_of_its_is_made[an-avatar]
=================== 3 failed, 700 passed in 62.78s (0:01:02) ===================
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

============================== 1 passed in 0.80s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_projects.py .          [100%]

============================== 1 passed in 0.75s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_projects.py .          [100%]

============================== 1 passed in 0.76s ===============================
```

## Reasons

``project_links`` copies no objects (migrate_copy.py ``ROW_OBJECT_STEPS``): a row of it naming one is refused, never copied naming a copy nobody made. This case: `an-avatar`. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (3 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's rebuilt commit and its carries (voc-eval3's lines in voc-lead.md, 12-06 14:35 to 12-07 06:59) and run again here.
