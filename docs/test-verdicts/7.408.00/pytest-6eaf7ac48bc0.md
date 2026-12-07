---
item: 7.408.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_projects.py::test_a_projects_registration_writes_only_what_is_missing[both-new]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migrate_copy_projects.py::test_a_projects_registration_writes_only_what_is_missing[both-new]'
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
______ test_a_projects_registration_writes_only_what_is_missing[both-new] ______
voc-datalake/lambda/shared/test/test_migrate_copy_projects.py:431: in test_a_projects_registration_writes_only_what_is_missing
    assert script.project_rules.register_project(COPY, 'proj_1', WS_ID, CREATED, _writes(script, **changed)) is wrote
E   AssertionError: assert False is True
E    +  where False = <function register_project at 0xf9b0edf266c0>({'pk': 'WS#ws_x#PROJECT_IDS', 'sk': 'proj_1', 'created_at': '2025-01-02T09:00:00+00:00'}, 'proj_1', 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8', '2025-01-02T09:00:00+00:00', RegistryWrites(put_together=<function <lambda> at 0xf9b0ef2cd2d0>, claim_of=<function _writes.<locals>.<lambda> at 0xf...ng=<function _writes.<locals>.<lambda> at 0xf9b0e8df4bf0>, same=<function _writes.<locals>.<lambda> at 0xf9b0e8df6a30>))
E    +    where <function register_project at 0xf9b0edf266c0> = <module 'migration_projects' from '<scratch>/voc-datalake/scripts/workspaces/migration_projects.py'>.register_project
E    +      where <module 'migration_projects' from '<scratch>/voc-datalake/scripts/workspaces/migration_projects.py'> = <module 'migrate_copy' from '<scratch>/voc-datalake/scripts/workspaces/migrate_copy.py'>.project_rules
E    +    and   RegistryWrites(put_together=<function <lambda> at 0xf9b0ef2cd2d0>, claim_of=<function _writes.<locals>.<lambda> at 0xf...ng=<function _writes.<locals>.<lambda> at 0xf9b0e8df4bf0>, same=<function _writes.<locals>.<lambda> at 0xf9b0e8df6a30>) = _writes(<module 'migrate_copy' from '<scratch>/voc-datalake/scripts/workspaces/migrate_copy.py'>, **{'put_together': <function <lambda> at 0xf9b0ef2cd2d0>})

FAILED voc-datalake/lambda/shared/test/test_migrate_copy_projects.py::test_a_projects_registration_writes_only_what_is_missing[both-new]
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

============================== 1 passed in 0.42s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_projects.py .          [100%]

============================== 1 passed in 0.42s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_projects.py .          [100%]

============================== 1 passed in 0.42s ===============================
```

## Reasons

`test_a_projects_registration_writes_only_what_is_missing`: as its name says. This case: `both-new`. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (3 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's rebuilt commit and its carries (voc-eval3's lines in voc-lead.md, 12-06 14:35 to 12-07 06:59) and run again here.
