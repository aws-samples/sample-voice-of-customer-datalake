---
item: 7.411.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_library.py::test_an_items_window_ends_at_its_writers_reach[naive-uploading-15]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migrate_copy_library.py::test_an_items_window_ends_at_its_writers_reach[naive-uploading-15]'
```

## Break

In `voc-datalake/scripts/workspaces/migration_library.py`, `return (now - started).total_seconds() < window` became `return (now - started).total_seconds() < window - 120`. In my scratch tree at train 18's frozen sha (a2c912d05) with the staged landing fix's nine files copied in from voc-mp-work's index (the tree above, 80f07eda); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_library.py b/voc-datalake/scripts/workspaces/migration_library.py
index a45b18194..06b329026 100644
--- a/voc-datalake/scripts/workspaces/migration_library.py
+++ b/voc-datalake/scripts/workspaces/migration_library.py
@@ -152,7 +152,7 @@ def in_flight(item: Mapping[str, Any], now: datetime) -> bool:
         # stuck there: named apart, for the operator to delete or re-upload it in the deployment first.
         raise Refused(ITEM_WINDOW_UNKNOWN)
     window = UPLOAD_WINDOW_SECONDS if pending else EXTRACTION_WINDOW_SECONDS
-    return (now - started).total_seconds() < window
+    return (now - started).total_seconds() < window - 120
 
 
 def check_row(row: Mapping[str, Any], items: Mapping[str, Mapping[str, Any]], now: datetime) -> None:
```

## Red

The test file run on this break; its section, red at its own assertion:

```
______ test_an_items_window_ends_at_its_writers_reach[naive-uploading-15] ______
voc-datalake/lambda/shared/test/test_migrate_copy_library.py:249: in test_an_items_window_ends_at_its_writers_reach
    assert (report['status'], report.get('reason')) == (('refused', 'library_item_in_flight') if refused
E   AssertionError: assert ('ready', None) == ('refused', '...em_in_flight')
E     
E     At index 0 diff: 'ready' != 'refused'
E     Use -v to get more diff

FAILED voc-datalake/lambda/shared/test/test_migrate_copy_library.py::test_an_items_window_ends_at_its_writers_reach[naive-uploading-15]
======================== 4 failed, 53 passed in 11.28s =========================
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

============================== 1 passed in 0.74s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_library.py .           [100%]

============================== 1 passed in 0.75s ===============================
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

## Reasons

Judged at the run's clock; a start without a zone is read as UTC (shared/timestamps.py ``parse_iso``). This case: `naive-uploading-15`. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (4 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's rebuilt commit and its carries (voc-eval3's lines in voc-lead.md, 12-06 14:35 to 12-07 06:59) and run again here.
