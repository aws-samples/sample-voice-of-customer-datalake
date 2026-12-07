---
item: 7.411.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_library.py::test_every_row_and_object_moves_under_defaults_keys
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

The test file run on this break; its section, red at its own assertion:

```
_____________ test_every_row_and_object_moves_under_defaults_keys ______________
voc-datalake/lambda/shared/test/test_migrate_copy_library.py:100: in test_every_row_and_object_moves_under_defaults_keys
    assert item['s3_key'] == f'ws/{ws}/{ORIGINAL}'
E   AssertionError: assert 'library/lib_...2c3d/original' == 'ws/ws_01M986...2c3d/original'
E     
E     - ws/ws_01M986025JV0MDPFV820CJ5XBV/library/lib_20250102090000_0a1b2c3d/original
E     + library/lib_20250102090000_0a1b2c3d/original

FAILED voc-datalake/lambda/shared/test/test_migrate_copy_library.py::test_every_row_and_object_moves_under_defaults_keys
======================== 1 failed, 56 passed in 10.75s =========================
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

============================== 1 passed in 0.83s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_library.py .           [100%]

============================== 1 passed in 0.81s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_library.py .           [100%]

============================== 1 passed in 0.79s ===============================
```

## Reasons

`test_every_row_and_object_moves_under_defaults_keys`: as its name says. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's rebuilt commit and its carries (voc-eval3's lines in voc-lead.md, 12-06 14:35 to 12-07 06:59) and run again here.
