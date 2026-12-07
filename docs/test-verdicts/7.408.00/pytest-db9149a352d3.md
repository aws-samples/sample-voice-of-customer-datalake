---
item: 7.408.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_runs.py::test_a_page_with_an_item_naming_a_workspace_writes_none_of_its_rows
digest: 8dddc1e142f5309ee9823cef7507bda3d67d1748d433218ba60e07d65ba8716c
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

3h-M2's copy of the projects (the voc-projects wave, P1): each project's rows, its document versions, its comment threads and the two registries into default, and a project's links in voc-participant…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_runs.py::test_a_page_with_an_item_naming_a_workspace_writes_none_of_its_rows
```

## Break

In `voc-datalake/scripts/workspaces/migrate_copy.py`, `_rewrite_page(by_family, transforms, table, ws, at)  # a row its rule refuses stops the page before any write` became `pass  # voc-eval3 break`. In my scratch tree at train 18's frozen sha (a2c912d05) with the staged landing fix's nine files copied in from voc-mp-work's index (the tree above, 80f07eda); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
index af9384bfa..749cf9745 100644
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -1926,7 +1926,7 @@ def _copy_one_page(store: Store, step: str, ws: str, key: bytes, families: Mappi
     noted = inline if inline is not None else []
     before = len(noted)
     transforms = _transforms(store, ws, apply=True, renew=renew, inline=noted)
-    _rewrite_page(by_family, transforms, table, ws, at)  # a row its rule refuses stops the page before any write
+    pass  # voc-eval3 break
     guard(by_family)
     copied_now = len(noted) > before
     if copied_now:
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_____ test_a_page_with_an_item_naming_a_workspace_writes_none_of_its_rows ______
voc-datalake/lambda/shared/test/test_migrate_copy_runs.py:314: in test_a_page_with_an_item_naming_a_workspace_writes_none_of_its_rows
    assert copies_of(deployment) == {}
E   AssertionError: assert {('WS#ws_01M9...12-02'}, ...}} == {}
E     
E     Left contains 4 more items:
E     {('WS#ws_01M986022QAWJH8SWYK25Q90HW#IMPORT_RUN', 'imp_1'): {'migrated_at': '2026-12-07T12:00:00.644787+00:00',
E                                                                 'migrated_from': {'pk': 'IMPORT_RUN',
E                                                                                   'sk': 'imp_1'},
E                                                                 'pk': 'WS#ws_01M986022QAWJH8SWYK25Q90HW#IMPORT_RUN',
E                                                                 'sk': 'imp_1',...
E     
E     ...Full output truncated, use '-vv' to show
---------------------------- Captured stdout setup -----------------------------
{"level":"INFO","location":"create_default:191","message":"Default created for the migration","timestamp":"2026-12-07 12:00:00,603+0000","service":"test-shared","workspace_id":"ws_01M986022QAWJH8SWYK25Q90HW"}
------------------------------ Captured log setup ------------------------------
INFO     test-shared:platform_workspaces.py:191 Default created for the migration
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_runs.py::test_a_page_with_an_item_naming_a_workspace_writes_none_of_its_rows
============================== 1 failed in 0.83s ===============================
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

voc-datalake/lambda/shared/test/test_migrate_copy_runs.py .              [100%]

============================== 1 passed in 0.78s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_runs.py .              [100%]

============================== 1 passed in 0.76s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_runs.py .              [100%]

============================== 1 passed in 0.78s ===============================
```

## Reasons

Every row's key rewrite runs before the page's first write in --apply, as in the dry run (migrate_copy.py ``_rewrite_page``): the page's other runs are not copied before the bad item is met. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's rebuilt commit and its carries (voc-eval3's lines in voc-lead.md, 12-06 14:35 to 12-07 06:59) and run again here.
- **Re-recorded** by voc-eval3/1: train 25's frozen sha (f260f3b6c): the entry moved with the M2 steps' edits to the copy engine and the files its test reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
