---
item: 7.408.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_projects.py::test_a_claim_naming_another_workspace_stops_the_step_and_is_never_overwritten[True]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migrate_copy_projects.py::test_a_claim_naming_another_workspace_stops_the_step_and_is_never_overwritten[True]'
```

## Break

In `voc-datalake/scripts/workspaces/migration_projects.py`, `raise Refused(CLAIMED_ELSEWHERE)` became `pass  # voc-eval3 break`. In my scratch tree at train 18's frozen sha (a2c912d05) with the staged landing fix's nine files copied in from voc-mp-work's index (the tree above, 80f07eda); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_projects.py b/voc-datalake/scripts/workspaces/migration_projects.py
index 2477fa222..4d7a8474c 100644
--- a/voc-datalake/scripts/workspaces/migration_projects.py
+++ b/voc-datalake/scripts/workspaces/migration_projects.py
@@ -276,7 +276,7 @@ def check_claims(projects: Iterable[str], ws: str, claim_of: Callable[[str], str
     for project in projects:
         claim = claim_of(project)
         if claim is not None and claim != ws:
-            raise Refused(CLAIMED_ELSEWHERE)
+            pass  # voc-eval3 break
 
 
 def claimed_at(row: Mapping[str, Any]) -> str:
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_ test_a_claim_naming_another_workspace_stops_the_step_and_is_never_overwritten[True] _
voc-datalake/lambda/shared/test/test_migrate_copy_projects.py:237: in test_a_claim_naming_another_workspace_stops_the_step_and_is_never_overwritten
    assert rows_by_key(deployment.projects) == before  # proj_1's registry row and claim not written either
    ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   AssertionError: assert {('COMMENT_SE...T', ...}, ...} == {('COMMENT_SE...T', ...}, ...}
E     
E     Omitting 10 identical items, use -vv to show
E     Left contains 2 more items:
E     {('PROJECT_ID#proj_1', 'CLAIM'): {'claimed_at': '2025-01-02T09:00:00+00:00',
E                                       'pk': 'PROJECT_ID#proj_1',
E                                       'sk': 'CLAIM',
E                                       'workspace_id': 'ws_01M9860C5CQTM2R4W0GS58J6EG'},...
E     
E     ...Full output truncated, use '-vv' to show

FAILED voc-datalake/lambda/shared/test/test_migrate_copy_projects.py::test_a_claim_naming_another_workspace_stops_the_step_and_is_never_overwritten[True]
======================== 2 failed, 432 passed in 25.78s ========================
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

============================== 1 passed in 1.25s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_projects.py .          [100%]

============================== 1 passed in 2.40s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_projects.py .          [100%]

============================== 1 passed in 2.78s ===============================
```

## Reasons

The page's claims are read before anything of it is written, in the dry run too: a page holding a project claimed elsewhere (proj_2, sorted after proj_1) leaves no project of it registered. This case: `True`. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's rebuilt commit and its carries (voc-eval3's lines in voc-lead.md, 12-06 14:35 to 12-07 06:59) and run again here.
