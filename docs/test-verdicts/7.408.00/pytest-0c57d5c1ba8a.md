---
item: 7.408.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_projects.py::test_a_rerun_after_a_stop_finds_its_registry_rows_and_claims_and_writes_none_again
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_projects.py::test_a_rerun_after_a_stop_finds_its_registry_rows_and_claims_and_writes_none_again
```

## Break

In `voc-datalake/scripts/workspaces/migration_projects.py`, `wrote = False` became `wrote = True`. In my scratch tree at train 18's frozen sha (a2c912d05) with the staged landing fix's nine files copied in from voc-mp-work's index (the tree above, 80f07eda); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_projects.py b/voc-datalake/scripts/workspaces/migration_projects.py
index 2477fa222..2a7851726 100644
--- a/voc-datalake/scripts/workspaces/migration_projects.py
+++ b/voc-datalake/scripts/workspaces/migration_projects.py
@@ -343,7 +343,7 @@ def register_project(copy: Mapping[str, Any], project: str, ws: str, at: str, wr
     there = writes.existing(copy)
     if there is not None and not writes.same(there, copy):
         raise Refused(REGISTRY_DIFFERS)
-    wrote = False
+    wrote = True
     if claim is None:
         wrote = writes.put_claim(project, at)
         if not wrote and writes.claim_of(project) != ws:
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_ test_a_rerun_after_a_stop_finds_its_registry_rows_and_claims_and_writes_none_again _
voc-datalake/lambda/shared/test/test_migrate_copy_projects.py:257: in test_a_rerun_after_a_stop_finds_its_registry_rows_and_claims_and_writes_none_again
    assert again['families']['projects'] == {'read': 6, 'copied': 0, 'already': 6, 'changed': 0,
E   AssertionError: assert {'read': 6, '...nged': 0, ...} == {'read': 6, '...nged': 0, ...}
E     
E     Omitting 9 identical items, use -vv to show
E     Differing items:
E     {'listed_already': 1} != {'listed_already': 2}
E     {'listed': 1} != {'listed': 0}
E     Use -v to get more diff

FAILED voc-datalake/lambda/shared/test/test_migrate_copy_projects.py::test_a_rerun_after_a_stop_finds_its_registry_rows_and_claims_and_writes_none_again
======================== 3 failed, 431 passed in 26.44s ========================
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

============================== 1 passed in 2.37s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_projects.py .          [100%]

============================== 1 passed in 1.36s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_projects.py .          [100%]

============================== 1 passed in 1.02s ===============================
```

## Reasons

`test_a_rerun_after_a_stop_finds_its_registry_rows_and_claims_and_writes_none_again`: as its name says. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (3 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's rebuilt commit and its carries (voc-eval3's lines in voc-lead.md, 12-06 14:35 to 12-07 06:59) and run again here.
