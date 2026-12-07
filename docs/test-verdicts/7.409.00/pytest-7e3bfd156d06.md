---
item: 7.409.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py::test_an_earlier_copy_of_a_source_changed_since_is_counted_and_never_overwritten[other-bytes]
digest: c5df5f1f4b1be568b6f18ebea32ea51868d862a3d85e749bec824bad11b4cc01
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py::test_an_earlier_copy_of_a_source_changed_since_is_counted_and_never_overwritten[other-bytes]'
```

## Break

In `voc-datalake/scripts/workspaces/migrate_copy.py`, `counts.objects_changed += 1  # the migration's own earlier copy, left for M3's delta` became `counts.objects_copied += 1  # voc-eval3 break`. In my scratch tree at train 18's frozen sha (a2c912d05) with the staged landing fix's nine files copied in from voc-mp-work's index (the tree above, 80f07eda); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
index af9384bfa..bb23ae2b1 100644
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -2015,7 +2015,7 @@ def _count_object(counts: copier.Counts, outcome: str, digest: str) -> None:
     if outcome == row_objects.ALREADY:
         counts.objects_already += 1
     elif outcome == row_objects.CHANGED:
-        counts.objects_changed += 1  # the migration's own earlier copy, left for M3's delta
+        counts.objects_copied += 1  # voc-eval3 break
     else:
         counts.objects_copied += 1
     counts.object_digests.append(digest)
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_ test_an_earlier_copy_of_a_source_changed_since_is_counted_and_never_overwritten[other-bytes] _
voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py:540: in test_an_earlier_copy_of_a_source_changed_since_is_counted_and_never_overwritten
    assert (report['outcome'], counts['objects_changed'], counts['objects_copied']) == ('copied', 1, 3)
E   AssertionError: assert ('copied', 0, 4) == ('copied', 1, 3)
E     
E     At index 1 diff: 0 != 1
E     Use -v to get more diff

FAILED voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py::test_an_earlier_copy_of_a_source_changed_since_is_counted_and_never_overwritten[other-bytes]
======================== 2 failed, 163 passed in 30.86s ========================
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

voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py .   [100%]

============================== 1 passed in 1.19s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py .   [100%]

============================== 1 passed in 1.16s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py .   [100%]

============================== 1 passed in 2.25s ===============================
```

## Reasons

Nothing but the migration writes under a migrating default's prefix: a copy there that is not the source's now is the migration's own earlier one of a source changed since (a page redone after a stop, a prototype's page republished at its key). It is counted ``objects_changed`` and left as it is for M3's delta, as a row's ``changed``; the step goes on (the engine's ``changed_ok``). This case: `other-bytes`. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's rebuilt commit and its carries (voc-eval3's lines in voc-lead.md, 12-06 14:35 to 12-07 06:59) and run again here.
