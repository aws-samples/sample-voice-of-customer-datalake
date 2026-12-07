---
item: 7.408.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_projects.py::test_the_series_registry_becomes_the_projects_list_of_its_series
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_projects.py::test_the_series_registry_becomes_the_projects_list_of_its_series
```

## Break

In `voc-datalake/scripts/workspaces/migration_projects.py`, `return {**comment_series_item(project, series, listed_at, workspace=scope),` became `return {**comment_series_item(project, series, listed_at + 'x', workspace=scope),`. In my scratch tree at train 18's frozen sha (a2c912d05) with the staged landing fix's nine files copied in from voc-mp-work's index (the tree above, 80f07eda); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_projects.py b/voc-datalake/scripts/workspaces/migration_projects.py
index 2477fa222..bd22d4dc6 100644
--- a/voc-datalake/scripts/workspaces/migration_projects.py
+++ b/voc-datalake/scripts/workspaces/migration_projects.py
@@ -310,7 +310,7 @@ def projects_item(item: dict[str, Any]) -> dict[str, Any]:
         return objects.rewritten(item)  # naming default's copies of its objects (P2), if it names any
     project, series, listed_at = series_listing({**item, 'sk': source['sk']})
     scope = WorkspaceScope(str(item['pk']).split('#', 2)[1])
-    return {**comment_series_item(project, series, listed_at, workspace=scope),
+    return {**comment_series_item(project, series, listed_at + 'x', workspace=scope),
             copier.MIGRATED_FROM: source, MIGRATED_AT: item[MIGRATED_AT]}
 
 
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_______ test_the_series_registry_becomes_the_projects_list_of_its_series _______
voc-datalake/lambda/shared/test/test_migrate_copy_projects.py:130: in test_the_series_registry_becomes_the_projects_list_of_its_series
    assert {name: value for name, value in listed.items() if name != MIGRATED_AT} == {
E   AssertionError: assert {'pk': 'WS#ws...+00:00x', ...} == {'pk': 'WS#ws...0+00:00', ...}
E     
E     Omitting 4 identical items, use -vv to show
E     Differing items:
E     {'listed_at': '2025-01-05T10:00:00+00:00x'} != {'listed_at': '2025-01-05T10:00:00+00:00'}
E     Use -v to get more diff

FAILED voc-datalake/lambda/shared/test/test_migrate_copy_projects.py::test_the_series_registry_becomes_the_projects_list_of_its_series
======================== 1 failed, 433 passed in 26.80s ========================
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

============================== 1 passed in 0.92s ===============================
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

============================== 1 passed in 0.82s ===============================
```

## Reasons

A workspace lists a commented series in its project's partition (shared/project_keys.py ``comment_series_item``); a copy under ``WS#{d}#COMMENT_SERIES_IDS`` would be a partition the delete never reads. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's rebuilt commit and its carries (voc-eval3's lines in voc-lead.md, 12-06 14:35 to 12-07 06:59) and run again here.
