---
item: 7.411.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_library.py::test_an_item_in_flight_refuses_the_step[True-uploading]
digest: ac504cb76894ab6e63dfe4995dbd953b94f7ea3c6da3b217b0ca5306d1f99adf
verdict: REJECT
evaluator: voc-eval3/1
author: voc-mp-c/author
sha: 688a5a0a4
tree: a543effef35e2650fe5631fe1cc747d900fbf677
checks:
  tests_item: true
  real_path: true
  fails_on_break: false
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M2's copy of the documents library (the voc-projects wave, P4): its items, slug guards, count and passages into default, each item's objects under ws/{d}/library/.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migrate_copy_library.py::test_an_item_in_flight_refuses_the_step[True-uploading]'
```

## Break

In `voc-datalake/scripts/workspaces/migration_library.py`, `if status not in ('pending', 'extracting'):` became `if True:`. In my scratch tree at train 18's frozen sha (a2c912d05) with the staged landing fix's nine files copied in from voc-mp-work's index (the tree above, 80f07eda); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_library.py b/voc-datalake/scripts/workspaces/migration_library.py
index a45b18194..1a4974ed0 100644
--- a/voc-datalake/scripts/workspaces/migration_library.py
+++ b/voc-datalake/scripts/workspaces/migration_library.py
@@ -143,7 +143,7 @@ def in_flight(item: Mapping[str, Any], now: datetime) -> bool:
         # or failed (``_fail`` keeps the token), at most the worker's 15 minutes from then.
         ended = parse_iso(item.get('extracted_at' if status == 'ready' else 'updated_at'))
         return ended is not None and (now - ended).total_seconds() < READY_OVERLAP_SECONDS
-    if status not in ('pending', 'extracting'):
+    if True:
         return False
     pending = status == 'pending'
     started = parse_iso(item.get('created_at' if pending else 'extract_started_at'))
```

## Red

The recorded break replayed on this tree. The test is red by a crash, NOT at its own assertion:

```
___________ test_an_item_in_flight_refuses_the_step[True-uploading] ____________
voc-datalake/lambda/shared/test/test_migrate_copy_library.py:208: in test_an_item_in_flight_refuses_the_step
    assert (report['status'], report['reason'], report['family']) == ('refused', 'library_item_in_flight', 'library')
                              ^^^^^^^^^^^^^^^^
E   KeyError: 'reason'
---------------------------- Captured stdout setup -----------------------------
{"level":"INFO","location":"create_default:195","message":"Default created for the migration","timestamp":"2026-12-11 12:00:00,560+0000","service":"test-shared","workspace_id":"ws_01M9JFJY1CMMFKHYNJC4BRKARX"}
------------------------------ Captured log setup ------------------------------
INFO     test-shared:platform_workspaces.py:195 Default created for the migration
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_library.py::test_an_item_in_flight_refuses_the_step[True-uploading]
============================== 1 failed in 0.82s ===============================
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

============================== 1 passed in 0.73s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_library.py .           [100%]

============================== 1 passed in 0.71s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_library.py .           [100%]

============================== 1 passed in 0.76s ===============================
```

## Reasons

`test_an_item_in_flight_refuses_the_step`: as its name says. This case: `True-uploading`. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (14 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's rebuilt commit and its carries (voc-eval3's lines in voc-lead.md, 12-06 14:35 to 12-07 06:59) and run again here.
- **Re-recorded** by voc-eval3/1: train 25's frozen sha (f260f3b6c): the entry moved with the M2 steps' edits to the copy engine and the files its test reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 26's frozen sha (296ec03c9): the entry moved with the train's edits to the copy engine, M1's families and the files its test reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.

## Why REJECT (train 47 (A), voc-eval3/1, at 688a5a0a4)

- **fails_on_break (false): no break of the rule is red at the test's own assertion.** The Red above is the recorded Break's replay, a crash (`KeyError: 'reason'`), which my re-record of 07:3x wrongly took as red (voc-lead 07:46). The rule is that an item pending or extracting within its window refuses the step; every break of it reads the item as settled, so the step copies it and ends ready, and a ready report carries no 'reason', so line 208's report['reason'] always raises KeyError before the comparison; refusing under another reason would still stop the step and so not break this rule.
- **The test-shape fix (for the item's author; the behaviour is unchanged):** At line 208, read the reason and family with report.get (assert (report['status'], report.get('reason'), report.get('family')) == ('refused', 'library_item_in_flight', 'library'), report), as lines 249 and 336 of the same file do.
