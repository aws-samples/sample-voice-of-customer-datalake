---
item: 7.411.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_library.py::test_every_row_and_object_moves_under_defaults_keys
digest: c709471b14e063a7e32f442bd3037ce070da104339024189851cf18784c6231f
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-c/author
sha: 6e618332404fe6075bbf1cbcaf2d8f9117084e8f
tree: 789524e2c5e9696aa921bf2064c0fa79ab2568e9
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_library.py::test_every_row_and_object_moves_under_defaults_keys
```

## Break

In `voc-datalake/scripts/workspaces/migration_library.py`, `return {**item, 's3_key': original_key(source_sk.removeprefix(ITEM_SK_PREFIX), workspace=WorkspaceScope(ws))}` became `return item`. In my scratch tree at train 18's frozen sha (a2c912d05) with the staged landing fix's nine files copied in from voc-mp-work's index (the tree above, 80f07eda); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_library.py b/voc-datalake/scripts/workspaces/migration_library.py
index a45b18194..cfa4196b4 100644
--- a/voc-datalake/scripts/workspaces/migration_library.py
+++ b/voc-datalake/scripts/workspaces/migration_library.py
@@ -200,7 +200,7 @@ def library_item(item: dict[str, Any]) -> dict[str, Any]:
     if not source_sk.startswith(ITEM_SK_PREFIX) or not item.get('s3_key'):
         return item
     ws = str(item['pk']).split('#', 2)[1]  # a copy's key always starts ``WS#{ws}#`` (migration_copy.py copied_item)
-    return {**item, 's3_key': original_key(source_sk.removeprefix(ITEM_SK_PREFIX), workspace=WorkspaceScope(ws))}
+    return item
 
 
 def register_page(rows: Iterable[Mapping[str, Any]], items: Mapping[str, Mapping[str, Any]],
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_____________ test_every_row_and_object_moves_under_defaults_keys ______________
voc-datalake/lambda/shared/test/test_migrate_copy_library.py:100: in test_every_row_and_object_moves_under_defaults_keys
    assert item['s3_key'] == f'ws/{ws}/{ORIGINAL}'
E   AssertionError: assert 'library/lib_...2c3d/original' == 'ws/ws_01M9JF...2c3d/original'
E     
E     - ws/ws_01M9JFJY3BSZHPVPEMR1AKKC4Q/library/lib_20250102090000_0a1b2c3d/original
E     + library/lib_20250102090000_0a1b2c3d/original
---------------------------- Captured stdout setup -----------------------------
{"level":"INFO","location":"create_default:195","message":"Default created for the migration","timestamp":"2026-12-11 12:00:00,623+0000","service":"test-shared","workspace_id":"ws_01M9JFJY3BSZHPVPEMR1AKKC4Q"}
------------------------------ Captured log setup ------------------------------
INFO     test-shared:platform_workspaces.py:195 Default created for the migration
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_library.py::test_every_row_and_object_moves_under_defaults_keys
============================== 1 failed in 0.96s ===============================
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

============================== 1 passed in 0.92s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_library.py .           [100%]

============================== 1 passed in 0.94s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_library.py .           [100%]

============================== 1 passed in 0.97s ===============================
```

## Reasons

`test_every_row_and_object_moves_under_defaults_keys`: as its name says. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's rebuilt commit and its carries (voc-eval3's lines in voc-lead.md, 12-06 14:35 to 12-07 06:59) and run again here.
- **Re-recorded** by voc-eval3/1: train 25's frozen sha (f260f3b6c): the entry moved with the M2 steps' edits to the copy engine and the files its test reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 26's frozen sha (296ec03c9): the entry moved with the train's edits to the copy engine, M1's families and the files its test reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 48's freeze (6e6183324): its rewrites moved the entry's digest; replayed once at the sha, its own Break, red at its own assertion. The Break above is the recorded one, replayed; the Red and Green above are this run's.
