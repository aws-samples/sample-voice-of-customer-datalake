---
item: 7.408.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_runs.py::test_a_page_with_an_item_naming_a_workspace_writes_none_of_its_rows
digest: 22a54df3b5df494331e98af7437fd3dfeb3dc02b127712e7bfcf445d9bb0edec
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

The test file run on this break; its section, red at its own assertion:

```
_____ test_a_page_with_an_item_naming_a_workspace_writes_none_of_its_rows ______
voc-datalake/lambda/shared/test/test_migrate_copy_runs.py:314: in test_a_page_with_an_item_naming_a_workspace_writes_none_of_its_rows
    assert copies_of(deployment) == {}
E   AssertionError: assert {('WS#ws_01M9...12-02'}, ...}} == {}
E     
E     Left contains 4 more items:
E     {('WS#ws_01M9860QDDYSQ4EJPCNQTN6M70#IMPORT_RUN', 'imp_1'): {'migrated_at': '2026-12-07T12:00:22.479328+00:00',
E                                                                 'migrated_from': {'pk': 'IMPORT_RUN',
E                                                                                   'sk': 'imp_1'},
E                                                                 'pk': 'WS#ws_01M9860QDDYSQ4EJPCNQTN6M70#IMPORT_RUN',
E                                                                 'sk': 'imp_1',...
E     
E     ...Full output truncated, use '-vv' to show

FAILED voc-datalake/lambda/shared/test/test_migrate_copy_runs.py::test_a_page_with_an_item_naming_a_workspace_writes_none_of_its_rows
======================== 1 failed, 433 passed in 28.97s ========================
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

voc-datalake/lambda/shared/test/test_migrate_copy_runs.py .              [100%]

============================== 1 passed in 0.74s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_runs.py .              [100%]

============================== 1 passed in 0.72s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_runs.py .              [100%]

============================== 1 passed in 0.79s ===============================
```

## Reasons

Every row's key rewrite runs before the page's first write in --apply, as in the dry run (migrate_copy.py ``_rewrite_page``): the page's other runs are not copied before the bad item is met. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's rebuilt commit and its carries (voc-eval3's lines in voc-lead.md, 12-06 14:35 to 12-07 06:59) and run again here.
