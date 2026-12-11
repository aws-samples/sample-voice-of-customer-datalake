---
item: 7.411.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_library.py::test_a_row_default_s_delete_could_not_reach_refuses_the_step[True-passages-of-an-item-the-library-does-not-hold]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migrate_copy_library.py::test_a_row_default_s_delete_could_not_reach_refuses_the_step[True-passages-of-an-item-the-library-does-not-hold]'
```

## Break

In `voc-datalake/scripts/workspaces/migration_library.py`, `raise Refused(ORPHAN_LIBRARY_CHUNKS if passage else ITEM_GONE)` became `raise Refused('voc_eval3_wrong_reason')`. In my scratch tree at train 18's frozen sha (a2c912d05) with the staged landing fix's nine files copied in from voc-mp-work's index (the tree above, 80f07eda); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_library.py b/voc-datalake/scripts/workspaces/migration_library.py
index a45b18194..47417048a 100644
--- a/voc-datalake/scripts/workspaces/migration_library.py
+++ b/voc-datalake/scripts/workspaces/migration_library.py
@@ -171,7 +171,7 @@ def check_row(row: Mapping[str, Any], items: Mapping[str, Mapping[str, Any]], no
     if passage and not sk.startswith(CHUNK_SK_PREFIX):
         raise Refused(UNKNOWN_LIBRARY_ROW)
     if item_id not in items:
-        raise Refused(ORPHAN_LIBRARY_CHUNKS if passage else ITEM_GONE)
+        raise Refused('voc_eval3_wrong_reason')
     item = items[item_id]
     if in_flight(item, now):
         raise Refused(ITEM_IN_FLIGHT)
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_ test_a_row_default_s_delete_could_not_reach_refuses_the_step[True-passages-of-an-item-the-library-does-not-hold] _
voc-datalake/lambda/shared/test/test_migrate_copy_library.py:316: in test_a_row_default_s_delete_could_not_reach_refuses_the_step
    assert (report['status'], report['reason'], report['family']) == ('refused', reason, 'library')
E   AssertionError: assert ('refused', '...n', 'library') == ('refused', '...s', 'library')
E     
E     At index 1 diff: 'voc_eval3_wrong_reason' != 'orphan_library_chunks'
E     Use -v to get more diff
---------------------------- Captured stdout setup -----------------------------
{"level":"INFO","location":"create_default:195","message":"Default created for the migration","timestamp":"2026-12-11 12:00:00,551+0000","service":"test-shared","workspace_id":"ws_01M9JFJY13VJA10H0K6PVHYMRH"}
------------------------------ Captured log setup ------------------------------
INFO     test-shared:platform_workspaces.py:195 Default created for the migration
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_library.py::test_a_row_default_s_delete_could_not_reach_refuses_the_step[True-passages-of-an-item-the-library-does-not-hold]
============================== 1 failed in 0.81s ===============================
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

============================== 1 passed in 0.77s ===============================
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

============================== 1 passed in 0.84s ===============================
```

## Reasons

`test_a_row_default_s_delete_could_not_reach_refuses_the_step`: as its name says. This case: `True-passages-of-an-item-the-library-does-not-hold`. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (3 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's rebuilt commit and its carries (voc-eval3's lines in voc-lead.md, 12-06 14:35 to 12-07 06:59) and run again here.
- **Re-recorded** by voc-eval3/1: train 25's frozen sha (f260f3b6c): the entry moved with the M2 steps' edits to the copy engine and the files its test reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 26's frozen sha (296ec03c9): the entry moved with the train's edits to the copy engine, M1's families and the files its test reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 48's freeze (6e6183324): its rewrites moved the entry's digest; replayed once at the sha, its own Break, red at its own assertion. The Break above is the recorded one, replayed; the Red and Green above are this run's.
