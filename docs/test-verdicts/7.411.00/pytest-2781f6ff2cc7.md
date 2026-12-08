---
item: 7.411.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_library.py::test_an_item_changed_during_the_run_has_its_new_text_copied
digest: 8a55a90e5e2401ef5727940c3a01c62a9d0c5cb2b1e71780925745dc4fde1130
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-c/author
sha: 296ec03c9d7ac5845da076f26c9b5b21cc3de85a
tree: 61b26226a97ab64bf130423aa71082431de16b50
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_library.py::test_an_item_changed_during_the_run_has_its_new_text_copied
```

## Break

In `voc-datalake/scripts/workspaces/migration_library.py`, `return [objects.Move(original, original_key(item_id, workspace=scope), FAMILY),; objects.Move(extracted, extracted_key(item_id, workspace=scope), FAMILY)]` became `return [objects.Move(original, original_key(item_id, workspace=scope), FAMILY)]  # voc-eval3 break`. In my scratch tree at train 18's frozen sha (a2c912d05) with the staged landing fix's nine files copied in from voc-mp-work's index (the tree above, 80f07eda); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_library.py b/voc-datalake/scripts/workspaces/migration_library.py
index a45b18194..e63c6fb47 100644
--- a/voc-datalake/scripts/workspaces/migration_library.py
+++ b/voc-datalake/scripts/workspaces/migration_library.py
@@ -189,8 +189,7 @@ def moves_of(item_id: str, ws: str) -> list[objects.Move]:
     scope = WorkspaceScope(ws)
     original = original_key(item_id, workspace=None)  # deployment: the source's original
     extracted = extracted_key(item_id, workspace=None)  # deployment: the source's text
-    return [objects.Move(original, original_key(item_id, workspace=scope), FAMILY),
-            objects.Move(extracted, extracted_key(item_id, workspace=scope), FAMILY)]
+    return [objects.Move(original, original_key(item_id, workspace=scope), FAMILY)]  # voc-eval3 break
 
 
 def library_item(item: dict[str, Any]) -> dict[str, Any]:
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_________ test_an_item_changed_during_the_run_has_its_new_text_copied __________
voc-datalake/lambda/shared/test/test_migrate_copy_library.py:372: in test_an_item_changed_during_the_run_has_its_new_text_copied
    assert _body(deployment, f'ws/{deployment.ws}/{EXTRACTED}') == OBJECTS[EXTRACTED][0]
E   AssertionError: assert None == b'the text'
E    +  where None = _body(namespace(store=Store(default_holder=<function store_for.<locals>.<lambda> at 0xe1a7f23a2e50>, meta=<function store_fo...S3 object at 0xe1a7f29b0ad0>, cmk='db9f9ab4-0829-4e31-83e6-8abd1152ed24', projects=dynamodb.Table(name='voc-projects')), 'ws/ws_01M9ARCS10TEMPESBSQ0TBJP92/library/lib_20250102090000_0a1b2c3d/extracted')
---------------------------- Captured stdout setup -----------------------------
{"level":"INFO","location":"create_default:191","message":"Default created for the migration","timestamp":"2026-12-08 12:00:00,547+0000","service":"test-shared","workspace_id":"ws_01M9ARCS10TEMPESBSQ0TBJP92"}
------------------------------ Captured log setup ------------------------------
INFO     test-shared:platform_workspaces.py:191 Default created for the migration
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_library.py::test_an_item_changed_during_the_run_has_its_new_text_copied
============================== 1 failed in 0.92s ===============================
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

============================== 1 passed in 0.86s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_library.py .           [100%]

============================== 1 passed in 0.87s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_library.py .           [100%]

============================== 1 passed in 0.86s ===============================
```

## Reasons

The once-a-run set keys an item by its state (migration_library.py ``state_of``): an item failed on its first page and ready by a later one has its objects moved again, its text copied then, never skipped. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (8 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's rebuilt commit and its carries (voc-eval3's lines in voc-lead.md, 12-06 14:35 to 12-07 06:59) and run again here.
- **Re-recorded** by voc-eval3/1: train 25's frozen sha (f260f3b6c): the entry moved with the M2 steps' edits to the copy engine and the files its test reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 26's frozen sha (296ec03c9): the entry moved with the train's edits to the copy engine, M1's families and the files its test reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
