---
item: 7.409.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py::test_each_object_is_copied_under_defaults_prefix_as_it_was
digest: b6dc60059d8292c1d38f300bd38a3850736122e28715fed78298cc78433dcb26
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-c/author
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

3h-M2's copy of the projects' objects (the voc-projects wave, P2): each object a project's rows name is copied under default's ws/{d}/ prefix before the row, and the row rewritten to name the copy, e…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py::test_each_object_is_copied_under_defaults_prefix_as_it_was
```

## Break

(Refitted to the code as it is now, the same rule: Default's prefix dropped from every row object's copy key, as the Break does (_ws_key returns the deployment's own key), with the engine's row_target no longer holding a target under ws/{d}/ (a bare key under a row prefix taken as it is), so the step stays ready and copied but every object's 'copy' is the deployment's own object found equal at its own key (counted already, none copied under default's prefix), and the test's own count assertion fails.) In `voc-datalake/scripts/workspaces/migration_row_objects.py`, `return f'ws/{ws}/{key}'` became `return key  # voc-eval3 break`. In my scratch tree at train 18's frozen sha (a2c912d05) with the staged landing fix's nine files copied in from voc-mp-work's index (the tree above, 80f07eda); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_objects.py b/voc-datalake/scripts/workspaces/migration_objects.py
index ee8b5f7ca..084fd9d60 100644
--- a/voc-datalake/scripts/workspaces/migration_objects.py
+++ b/voc-datalake/scripts/workspaces/migration_objects.py
@@ -663,7 +663,7 @@ def row_target(ws: str, key: str) -> str:
     empty, ``.`` or ``..``); ValueError otherwise, so no caller writes another workspace's keys, outside default's
     row prefixes, or at a key that names another place than it reads."""
     prefix = f'ws/{ws}/'
-    rest = key[len(prefix):] if key.startswith(prefix) else ''
+    rest = key[len(prefix):] if key.startswith(prefix) else key  # voc-eval3 break
     if not rest.startswith(ROW_PREFIXES) or not has_plain_segments(rest):
         raise ValueError("a row object's copy is under default's own row prefixes, its segments plain")
     return key
diff --git a/voc-datalake/scripts/workspaces/migration_row_objects.py b/voc-datalake/scripts/workspaces/migration_row_objects.py
index ccb3aacb7..e5ad4631f 100644
--- a/voc-datalake/scripts/workspaces/migration_row_objects.py
+++ b/voc-datalake/scripts/workspaces/migration_row_objects.py
@@ -120,7 +120,7 @@ class Move:
 
 
 def _ws_key(ws: str, key: str) -> str:
-    return f'ws/{ws}/{key}'
+    return key  # voc-eval3 break
 
 
 def _project_of_pk(pk: object) -> str | None:
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
__________ test_each_object_is_copied_under_defaults_prefix_as_it_was __________
voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py:104: in test_each_object_is_copied_under_defaults_prefix_as_it_was
    assert {name: report['families']['projects'][name] for name in COPIED_OBJECTS} == COPIED_OBJECTS
E   AssertionError: assert {'objects_cop...sing': 0, ...} == {'objects_cop...sing': 0, ...}
E     
E     Omitting 3 identical items, use -vv to show
E     Differing items:
E     {'objects_already': 4} != {'objects_already': 0}
E     {'objects_copied': 0} != {'objects_copied': 4}
E     Use -v to get more diff
---------------------------- Captured stdout setup -----------------------------
{"level":"INFO","location":"create_default:195","message":"Default created for the migration","timestamp":"2026-12-11 12:00:00,602+0000","service":"test-shared","workspace_id":"ws_01M9JFJY2PYS2ZPNS9B71H64TV"}
------------------------------ Captured log setup ------------------------------
INFO     test-shared:platform_workspaces.py:195 Default created for the migration
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py::test_each_object_is_copied_under_defaults_prefix_as_it_was
============================== 1 failed in 0.91s ===============================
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

voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py .   [100%]

============================== 1 passed in 0.84s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py .   [100%]

============================== 1 passed in 0.84s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py .   [100%]

============================== 1 passed in 0.83s ===============================
```

## Reasons

`test_each_object_is_copied_under_defaults_prefix_as_it_was`: as its name says. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (25 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's rebuilt commit and its carries (voc-eval3's lines in voc-lead.md, 12-06 14:35 to 12-07 06:59) and run again here.
- **Re-recorded** by voc-eval3/1: train 20's frozen sha (23b785e67) with its two staged landing fixes (tree a3dcd59f): the entry moved with 7.421.00's and the fixes' edits; the verdict's own break replayed (the step's report the opposite outcome, red on the test's own assert line) The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 21's frozen sha (b57e61415): the entry moved with 7.422.00's edits to its test file; the verdict's own break replayed (default's prefix dropped from the copies' keys: the copy's own verify refuses, so the report holds no outcome and the test's own assert line raises KeyError on it, red at its assertion by the standard voc-eval and I agree) The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 25's frozen sha (f260f3b6c): the entry moved with the M2 steps' edits to the copy engine and the files its test reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 26's frozen sha (296ec03c9): the entry moved with the train's edits to the copy engine, M1's families and the files its test reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 38's freeze (ecf475a6b, voc-lead's CodeQL fix staged: tree 4bba21ee): train 38's test changes (7.520.00's among them) moved the digest; the test and its Break unchanged. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): the replayed Break crashed before the test's own assertion (voc-lead 07:46); the test unchanged, its Break refitted by hand to the same rule, red at its own assertion, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
