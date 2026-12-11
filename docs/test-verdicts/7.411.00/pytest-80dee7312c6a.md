---
item: 7.411.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_library.py::test_an_item_whose_window_cannot_be_read_refuses_by_its_own_name[True-an-unreadable-start]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migrate_copy_library.py::test_an_item_whose_window_cannot_be_read_refuses_by_its_own_name[True-an-unreadable-start]'
```

## Break

(Refitted to the code as it is now, the same rule: An item pending or extracting whose start cannot be read is refused under the generic in-flight name (library_item_in_flight, 'rerun once it settled', which it never does) instead of its own library_item_window_unknown, so it is no longer named apart for the operator to delete or re-upload.) In `voc-datalake/scripts/workspaces/migration_library.py`, `raise Refused(ITEM_WINDOW_UNKNOWN)` became `return False`. In my scratch tree at train 18's frozen sha (a2c912d05) with the staged landing fix's nine files copied in from voc-mp-work's index (the tree above, 80f07eda); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_library.py b/voc-datalake/scripts/workspaces/migration_library.py
index a45b18194..2be73237c 100644
--- a/voc-datalake/scripts/workspaces/migration_library.py
+++ b/voc-datalake/scripts/workspaces/migration_library.py
@@ -150,7 +150,7 @@ def in_flight(item: Mapping[str, Any], now: datetime) -> bool:
     if started is None:
         # The app's own window checks never read such an item as over either (shared/library_store.py), so it is
         # stuck there: named apart, for the operator to delete or re-upload it in the deployment first.
-        raise Refused(ITEM_WINDOW_UNKNOWN)
+        raise Refused(ITEM_IN_FLIGHT)  # voc-eval3 break
     window = UPLOAD_WINDOW_SECONDS if pending else EXTRACTION_WINDOW_SECONDS
     return (now - started).total_seconds() < window
 
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_ test_an_item_whose_window_cannot_be_read_refuses_by_its_own_name[True-an-unreadable-start] _
voc-datalake/lambda/shared/test/test_migrate_copy_library.py:224: in test_an_item_whose_window_cannot_be_read_refuses_by_its_own_name
    assert (report['status'], report['reason']) == ('refused', 'library_item_window_unknown')
E   AssertionError: assert ('refused', '...em_in_flight') == ('refused', '...ndow_unknown')
E     
E     At index 1 diff: 'library_item_in_flight' != 'library_item_window_unknown'
E     Use -v to get more diff
---------------------------- Captured stdout setup -----------------------------
{"level":"INFO","location":"create_default:195","message":"Default created for the migration","timestamp":"2026-12-11 12:00:00,739+0000","service":"test-shared","workspace_id":"ws_01M9JFJY6YQHGEGT0932TSA3AE"}
------------------------------ Captured log setup ------------------------------
INFO     test-shared:platform_workspaces.py:195 Default created for the migration
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_library.py::test_an_item_whose_window_cannot_be_read_refuses_by_its_own_name[True-an-unreadable-start]
============================== 1 failed in 1.05s ===============================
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

============================== 1 passed in 0.93s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_library.py .           [100%]

============================== 1 passed in 0.89s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_library.py .           [100%]

============================== 1 passed in 0.90s ===============================
```

## Reasons

The app's own window checks never read such an item as over (it stays pending or extracting): named apart, for the operator to delete or re-upload it in the deployment first. This case: `True-an-unreadable-start`. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (4 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's rebuilt commit and its carries (voc-eval3's lines in voc-lead.md, 12-06 14:35 to 12-07 06:59) and run again here.
- **Re-recorded** by voc-eval3/1: train 25's frozen sha (f260f3b6c): the entry moved with the M2 steps' edits to the copy engine and the files its test reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 26's frozen sha (296ec03c9): the entry moved with the train's edits to the copy engine, M1's families and the files its test reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): the replayed Break crashed before the test's own assertion (voc-lead 07:46); the test unchanged, its Break refitted by hand to the same rule, red at its own assertion, as (A). Judgment call for the reviewer: the recorded Break dropped the refusal (return False: the item copied), which no change can bring to line 223's assertion (a ready report has no 'reason'); this refit breaks the 'refuses by its own name' half of the rule (the test's name, its docstring's 'named apart'), not the refusal itself. If that is judged a different rule, take reject with shape_fix: report.get('reason') at line 223. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 48's freeze (6e6183324): its rewrites moved the entry's digest; replayed once at the sha, its own Break, red at its own assertion. The Break above is the recorded one, replayed; the Red and Green above are this run's.
