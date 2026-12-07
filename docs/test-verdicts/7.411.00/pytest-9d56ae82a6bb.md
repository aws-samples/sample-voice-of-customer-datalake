---
item: 7.411.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_library.py::test_the_library_step_without_its_guard_fails_closed_and_writes_nothing[True]
digest: 4c6685635eb681d56e814420f61be3f421d1f92933280ddc53b36f87e81ca767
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

The test file run on this break; its section, red at its own assertion:

```
_ test_the_library_step_without_its_guard_fails_closed_and_writes_nothing[True] _
voc-datalake/lambda/shared/test/test_migrate_copy_library.py:336: in test_the_library_step_without_its_guard_fails_closed_and_writes_nothing
    assert (report['status'], report.get('reason')) == ('refused', 'registries_unread')
E   AssertionError: assert ('refused', '...wrong_reason') == ('refused', '...tries_unread')
E     
E     At index 1 diff: 'voc_eval3_wrong_reason' != 'registries_unread'
E     Use -v to get more diff

FAILED voc-datalake/lambda/shared/test/test_migrate_copy_library.py::test_the_library_step_without_its_guard_fails_closed_and_writes_nothing[True]
======================== 2 failed, 55 passed in 13.08s =========================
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

voc-datalake/lambda/shared/test/test_migrate_copy_library.py .           [100%]

============================== 1 passed in 0.76s ===============================
```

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

============================== 1 passed in 0.69s ===============================
```

## Reasons

The registration keys on the step, never the guard's type: a library step whose guard read no items (another guard put in its place) refuses by name before any write, in the dry run too: no passage copied without its item row, no object copied. This case: `True`. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's rebuilt commit and its carries (voc-eval3's lines in voc-lead.md, 12-06 14:35 to 12-07 06:59) and run again here.
