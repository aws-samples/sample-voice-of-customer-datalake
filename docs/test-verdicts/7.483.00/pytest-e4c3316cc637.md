---
item: 7.483.00
test: voc-datalake/lambda/shared/test/test_migration_mark_guard.py::test_under_the_freeze_with_no_mark_an_active_default_is_not_reached
digest: 23b6f5ae28636d09b98ce90edea951588511570bb7280e2d22c9c0f065a01b21
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-e/m3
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

3h-M3, the cut-over: under the freeze, a mark naming another workspace than the slug guard's default stops a deployment erasure, named, instead of letting it miss default's copies (7.505.00's review…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_mark_guard.py::test_under_the_freeze_with_no_mark_an_active_default_is_not_reached
```

## Break

In `voc-datalake/lambda/shared/platform_workspaces.py`, `return holder if marks_the_default(table, holder) else None` became `return holder  # voc-eval3 break`. In my scratch tree at train 31's frozen sha (698db5706) with the landing fixes staged (tree 25b4f4f7, the staged files copied in and checked equal to the index); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/platform_workspaces.py b/voc-datalake/lambda/shared/platform_workspaces.py
--- a/voc-datalake/lambda/shared/platform_workspaces.py
+++ b/voc-datalake/lambda/shared/platform_workspaces.py
@@ -237,7 +237,7 @@
     # under the freeze only, and strictly: a faulty mark raises (fails closed), never reaches nothing
     if not deployment_frozen(table):
         return None
-    return holder if marks_the_default(table, holder) else None
+    return holder  # voc-eval3 break
 
 
 def marks_the_default(table: Any, default: str) -> bool:
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_____ test_under_the_freeze_with_no_mark_an_active_default_is_not_reached ______
voc-datalake/lambda/shared/test/test_migration_mark_guard.py:49: in test_under_the_freeze_with_no_mark_an_active_default_is_not_reached
    assert migrating_default(workspaces) is None
E   AssertionError: assert 'ws_01M9DASFXGZYAYGPTBMCHAM0JA' is None
E    +  where 'ws_01M9DASFXGZYAYGPTBMCHAM0JA' = migrating_default(dynamodb.Table(name='voc-workspaces'))
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"create_default:195","message":"Default created for the migration","timestamp":"2026-12-09 12:00:00,436+0000","service":"test-shared","workspace_id":"ws_01M9DASFXGZYAYGPTBMCHAM0JA"}
------------------------------ Captured log call -------------------------------
INFO     test-shared:platform_workspaces.py:195 Default created for the migration
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migration_mark_guard.py::test_under_the_freeze_with_no_mark_an_active_default_is_not_reached
============================== 1 failed in 0.54s ===============================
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

voc-datalake/lambda/shared/test/test_migration_mark_guard.py .           [100%]

============================== 1 passed in 0.51s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migration_mark_guard.py .           [100%]

============================== 1 passed in 0.51s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migration_mark_guard.py .           [100%]

============================== 1 passed in 0.52s ===============================
```

## Reasons

`test_under_the_freeze_with_no_mark_an_active_default_is_not_reached`: as its name says. Real path: the strict mark reader (shared/migration_mark.py ``mark_names``, shared/platform_workspaces.py ``migrating_default`` and ``marks_the_default``) on moto's voc-workspaces; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (5 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by another evaluator on the helper's own commit; these breaks are mine, written here on the carried code.
- **Re-recorded** by voc-eval3/1: train 34's frozen sha (740b2ee67, nothing staged): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
