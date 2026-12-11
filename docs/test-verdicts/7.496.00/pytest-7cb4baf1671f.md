---
item: 7.496.00
test: voc-datalake/lambda/shared/test/test_migration_mark_guard_row.py::test_a_guard_naming_no_workspace_under_the_freeze_with_no_mark_yet_raises
digest: 2b8cc18906efc9253f194a6926106e5aa94c80c8824b1e49bca820480f73d068
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-e/m3
sha: 688a5a0a4dc7564504f96338befcc35e1d51dfd1
tree: a543effef35e2650fe5631fe1cc747d900fbf677
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M3, the cut-over: under M3's freeze, a slug guard row that names no workspace stops a deployment erasure, named, instead of letting it miss default's copies (7.483.00's review F-1 and S-1; voc-lead's 13:3x decision…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_mark_guard_row.py::test_a_guard_naming_no_workspace_under_the_freeze_with_no_mark_yet_raises
```

## Break

In `voc-datalake/lambda/shared/platform_workspaces.py`, `if deployment_frozen(table):` became `if False:  # voc-eval3 break`. In my scratch tree at train 34's frozen sha (740b2ee67, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/platform_workspaces.py b/voc-datalake/lambda/shared/platform_workspaces.py
--- a/voc-datalake/lambda/shared/platform_workspaces.py
+++ b/voc-datalake/lambda/shared/platform_workspaces.py
@@ -243,7 +243,7 @@
         # the mark), and nothing removes or rewrites the guard (the hard delete keeps it with its id), so a guard row
         # naming no workspace, or none at all, under it is a fault (voc-lead's F-1 (a)): stop the erasure, never miss
         # default's copies. The freeze is read only now; the mark only to name the double fault
-        if deployment_frozen(table):
+        if False:  # voc-eval3 break
             mark_names_without_a_guard(table)   # GuardAndMarkFaulty for a malformed mark
             raise FaultyGuard('the slug guard names no workspace under the cut-over freeze')
         return None
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
__ test_a_guard_naming_no_workspace_under_the_freeze_with_no_mark_yet_raises ___
voc-datalake/lambda/shared/test/test_migration_mark_guard_row.py:66: in test_a_guard_naming_no_workspace_under_the_freeze_with_no_mark_yet_raises
    with pytest.raises(FaultyGuard, match='slug guard names no workspace under the cut-over freeze'):
         ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   Failed: DID NOT RAISE FaultyGuard
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migration_mark_guard_row.py::test_a_guard_naming_no_workspace_under_the_freeze_with_no_mark_yet_raises
============================== 1 failed in 0.50s ===============================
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

voc-datalake/lambda/shared/test/test_migration_mark_guard_row.py .       [100%]

============================== 1 passed in 0.46s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migration_mark_guard_row.py .       [100%]

============================== 1 passed in 0.46s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migration_mark_guard_row.py .       [100%]

============================== 1 passed in 0.46s ===============================
```

## Reasons

The commit review on b07934dd6: M3's freeze stands only once M2 made default (still migrating before the mark), so a guard naming no workspace under it is a fault there too, never no default (a quiet miss of its copies). Real path: the strict mark reader (shared/migration_mark.py ``mark_names``, shared/platform_workspaces.py ``migrating_default`` and ``marks_the_default``) on moto's voc-workspaces; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (10 red in the run). Green 3/3 after the restore; no clock or sleep. Its breaks written here, at the frozen sha.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
