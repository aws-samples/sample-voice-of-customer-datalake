---
item: 7.411.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_library.py::test_the_library_step_without_its_guard_fails_closed_and_writes_nothing[True]
digest: 740b6495b4b0aff6ee0c229f017e07d253fee7d58fb8063b4f88c851ac0aa4ce
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-c/author
sha: f260f3b6c263efdb50dd476d1c767639204ccf8d
tree: cca153431ac931ec58d47cdef2107e3df106acd8
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M2's copy of the documents library (the voc-projects wave, P4): its items, slug guards, count and passages into default, each item's objects under ws/{d}/library/.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migrate_copy_library.py::test_the_library_step_without_its_guard_fails_closed_and_writes_nothing[True]'
```

## Break

In `voc-datalake/scripts/workspaces/migrate_copy.py`, `raise copier.ItemRefused(library_rules.FAMILY, REGISTRIES_UNREAD)` became `raise copier.ItemRefused(library_rules.FAMILY, 'voc_eval3_wrong_reason')`. In my scratch tree at train 18's frozen sha (a2c912d05) with the staged landing fix's nine files copied in from voc-mp-work's index (the tree above, 80f07eda); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
index af9384bfa..6eb2931e2 100644
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -1342,7 +1342,7 @@ def _library_read(step: str, guard: PageGuard) -> Mapping[str, Mapping[str, Any]
         return None
     items = guard.items if isinstance(guard, LibraryRegistries) else None
     if items is None:
-        raise copier.ItemRefused(library_rules.FAMILY, REGISTRIES_UNREAD)
+        raise copier.ItemRefused(library_rules.FAMILY, 'voc_eval3_wrong_reason')
     return items
 
 
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_ test_the_library_step_without_its_guard_fails_closed_and_writes_nothing[True] _
voc-datalake/lambda/shared/test/test_migrate_copy_library.py:336: in test_the_library_step_without_its_guard_fails_closed_and_writes_nothing
    assert (report['status'], report.get('reason')) == ('refused', 'registries_unread')
E   AssertionError: assert ('refused', '...wrong_reason') == ('refused', '...tries_unread')
E     
E     At index 1 diff: 'voc_eval3_wrong_reason' != 'registries_unread'
E     Use -v to get more diff
---------------------------- Captured stdout setup -----------------------------
{"level":"INFO","location":"create_default:191","message":"Default created for the migration","timestamp":"2026-12-07 12:00:00,575+0000","service":"test-shared","workspace_id":"ws_01M986021VYD440939XHMZVK2Z"}
------------------------------ Captured log setup ------------------------------
INFO     test-shared:platform_workspaces.py:191 Default created for the migration
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_library.py::test_the_library_step_without_its_guard_fails_closed_and_writes_nothing[True]
============================== 1 failed in 0.80s ===============================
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

voc-datalake/lambda/shared/test/test_migrate_copy_library.py .           [100%]

============================== 1 passed in 0.71s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_library.py .           [100%]

============================== 1 passed in 0.77s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_library.py .           [100%]

============================== 1 passed in 0.77s ===============================
```

## Reasons

The registration keys on the step, never the guard's type: a library step whose guard read no items (another guard put in its place) refuses by name before any write, in the dry run too: no passage copied without its item row, no object copied. This case: `True`. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's rebuilt commit and its carries (voc-eval3's lines in voc-lead.md, 12-06 14:35 to 12-07 06:59) and run again here.
- **Re-recorded** by voc-eval3/1: train 25's frozen sha (f260f3b6c): the entry moved with the M2 steps' edits to the copy engine and the files its test reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
