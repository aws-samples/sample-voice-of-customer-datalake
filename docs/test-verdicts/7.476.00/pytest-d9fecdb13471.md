---
item: 7.476.00
test: voc-datalake/lambda/shared/test/test_migration_mark_strict.py::test_once_the_freeze_is_gone_a_malformed_mark_reaches_nothing
digest: 7827cffbd70db72b57e10a6dbbcee39701e742d465b704b650279924cf74ae2a
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-e/m3
sha: 698db5706011bbda3d798443396de5e31dc25818
tree: 25b4f4f77d93f4c95c05143483be2f1e07a8f1c7
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M3, the cut-over, M3-4 part 2: the mark's writer (docs/multi-workspace.md, "The cut-over mark", step 4).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_mark_strict.py::test_once_the_freeze_is_gone_a_malformed_mark_reaches_nothing
```

## Break

In `voc-datalake/lambda/shared/platform_workspaces.py`, `return None` became `return holder  # voc-eval3 break`. In my scratch tree at train 31's frozen sha (698db5706) with the landing fixes staged (tree 25b4f4f7, the staged files copied in and checked equal to the index); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/platform_workspaces.py b/voc-datalake/lambda/shared/platform_workspaces.py
--- a/voc-datalake/lambda/shared/platform_workspaces.py
+++ b/voc-datalake/lambda/shared/platform_workspaces.py
@@ -236,7 +236,7 @@
         return holder
     # under the freeze only, and strictly: a faulty mark raises (fails closed), never reaches nothing
     if not deployment_frozen(table):
-        return None
+        return holder  # voc-eval3 break
     return holder if marks_the_default(table, holder) else None
 
 
```

## Red

The test file run on this break; its section, red at its own assertion:

```
________ test_once_the_freeze_is_gone_a_malformed_mark_reaches_nothing _________
voc-datalake/lambda/shared/test/test_migration_mark_strict.py:52: in test_once_the_freeze_is_gone_a_malformed_mark_reaches_nothing
    assert migrating_default(workspaces) is None
E   AssertionError: assert 'ws_01M9DASG3NC6EE7NP5HD11C3DK' is None
E    +  where 'ws_01M9DASG3NC6EE7NP5HD11C3DK' = migrating_default(dynamodb.Table(name='voc-workspaces'))

FAILED voc-datalake/lambda/shared/test/test_migration_mark_strict.py::test_once_the_freeze_is_gone_a_malformed_mark_reaches_nothing
========================= 2 failed, 8 passed in 1.31s ==========================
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

voc-datalake/lambda/shared/test/test_migration_mark_strict.py .          [100%]

============================== 1 passed in 0.52s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migration_mark_strict.py .          [100%]

============================== 1 passed in 0.54s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migration_mark_strict.py .          [100%]

============================== 1 passed in 0.55s ===============================
```

## Reasons

`test_once_the_freeze_is_gone_a_malformed_mark_reaches_nothing`: as its name says. Real path: the strict mark reader (shared/migration_mark.py ``mark_names``, shared/platform_workspaces.py ``migrating_default`` and ``marks_the_default``) on moto's voc-workspaces; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by another evaluator on the helper's own commit; these breaks are mine, written here on the carried code.
