---
item: 7.408.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_projects.py::test_a_series_whose_listing_time_moved_since_is_counted_changed_never_a_stop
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_projects.py::test_a_series_whose_listing_time_moved_since_is_counted_changed_never_a_stop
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
_ test_a_series_whose_listing_time_moved_since_is_counted_changed_never_a_stop _
voc-datalake/lambda/shared/test/test_migrate_copy_projects.py:249: in test_a_series_whose_listing_time_moved_since_is_counted_changed_never_a_stop
    assert (report['families']['projects']['changed'], report['families']['projects']['listed_already']) == (1, 2)
E   assert (1, 1) == (1, 2)
E     
E     At index 1 diff: 1 != 2
E     Use -v to get more diff

FAILED voc-datalake/lambda/shared/test/test_migrate_copy_projects.py::test_a_series_whose_listing_time_moved_since_is_counted_changed_never_a_stop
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

============================== 1 passed in 1.48s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_projects.py .          [100%]

============================== 1 passed in 2.58s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_projects.py .          [100%]

============================== 1 passed in 1.31s ===============================
```

## Reasons

A review link's create rewrites the deployment's series row (its ``listed_at``, unconditioned): a rerun finds default's list row the migration's own earlier copy, so it registers it as there and the Scan counts it changed, left for M3's delta. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (3 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's rebuilt commit and its carries (voc-eval3's lines in voc-lead.md, 12-06 14:35 to 12-07 06:59) and run again here.
