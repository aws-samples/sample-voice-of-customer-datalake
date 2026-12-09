---
item: 7.503.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_page_check.py::test_an_object_walk_stops_on_the_page_after_default_left_migrating_writing_nothing_more[opened]
digest: 90a17520399bbd5e5094100f669a1551c5068cdca3ab9353929ae23ca352c23f
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-h
sha: 740b2ee67d10e00388c7fb8af9e69e862619880e
tree: 1b6b4f4fa64ff5445b17c40386d4edb929c7b4f9
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M2/M3: each page of a walk reads default's META again under its hold (voc-eval2's 03:15 observation on 7.501.00).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migrate_copy_page_check.py::test_an_object_walk_stops_on_the_page_after_default_left_migrating_writing_nothing_more[opened]'
```

## Break

In `voc-datalake/scripts/workspaces/migrate_copy.py`, `names = tuple(plan.prefixes); _still_migrating(store, ws)  # opened or deleted since the last page: nothing more written` became `names = tuple(plan.prefixes)  # voc-eval3 break`. In my scratch tree at train 34's frozen sha (740b2ee67, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -2978,8 +2978,7 @@
     copied object by object (up to ``PAGE_BYTES``; the S3 import originals left behind and counted), the hold renewed
     before each write (PageLockHeld when it was lost), then its digest records and the checkpoint written; the next
     cursor (None at the walk's end) and the left-behind counts the checkpoint now holds."""
-    names = tuple(plan.prefixes)
-    _still_migrating(store, ws)  # opened or deleted since the last page: nothing more written
+    names = tuple(plan.prefixes)  # voc-eval3 break
     walked = copier.walk_step(plan.step, store.delta)  # M2's step, or M3's delta pass of it
     standing = copier.resumed(store.checkpoint(copier.checkpoint_key(ws, plan.store_name, walked)), names)
     if (standing.pages, standing.cursor, standing.done) != (page - 1, dict(cursor) if cursor else None, False):
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_ test_an_object_walk_stops_on_the_page_after_default_left_migrating_writing_nothing_more[opened] _
voc-datalake/lambda/shared/test/test_migrate_copy_page_check.py:138: in test_an_object_walk_stops_on_the_page_after_default_left_migrating_writing_nothing_more
    assert (report['status'], report.get('reason'), report['pages']) == ('refused', 'default_not_migrating', 1)
E   AssertionError: assert ('ready', None, 3) == ('refused', '...migrating', 1)
E     
E     At index 0 diff: 'ready' != 'refused'
E     Use -v to get more diff

FAILED voc-datalake/lambda/shared/test/test_migrate_copy_page_check.py::test_an_object_walk_stops_on_the_page_after_default_left_migrating_writing_nothing_more[opened]
========================= 2 failed, 10 passed in 3.29s =========================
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

voc-datalake/lambda/shared/test/test_migrate_copy_page_check.py .        [100%]

============================== 1 passed in 0.79s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_page_check.py .        [100%]

============================== 1 passed in 0.74s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_page_check.py .        [100%]

============================== 1 passed in 0.75s ===============================
```

## Reasons

`test_an_object_walk_stops_on_the_page_after_default_left_migrating_writing_nothing_more`: as its name says. This case: `opened`. Real path: M2's and M3's walks (scripts/workspaces/migrate_copy.py, rows, objects and delta-gone) over moto's tables and bucket; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Judged as plumbing: each test red on an isolating break of the per-page check it holds; written here, at the frozen sha.
