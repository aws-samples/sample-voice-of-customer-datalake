---
item: 7.533.00
test: voc-datalake/lambda/shared/test/test_migrate_opening_hold.py::test_a_hold_lost_before_the_record_stops_named
digest: 19802b16501014f90126e1a8edf78cd6629c6eec30eb6a3d64158c7d615cb9e3
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-e/m3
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

3h-M3, the cut-over, slice M3-5: the hold, the design's step 6 (an operator's script; `run --apply` and `resume --apply` stay refused from the command line until M3-3b's verify and its read-back and M2's counters' rebuild land). The hold is a stopped run: `run --hold` ends after step 5's routes with the freeze and the mark standing, and `resume` takes step 7 in a new run, within `--hold-max`, or M4's rollback takes the way back. A stopped run frees the migration lock, so the erasure and the retention window now read the hold and wait while it stands (TENETS.md D5's row).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_opening_hold.py::test_a_hold_lost_before_the_record_stops_named
```

## Break

(Refitted to the code as it is now, the same rule: a hold lost before the record no longer stops it: the run's hold is renewed only after the alarm and the hold are written, so a lost hold still records the hold before the stop lock_lost.) In `voc-datalake/scripts/workspaces/migrate_opening.py`, `if not _renewed(guard):` became `if False:  # voc-eval3 break`. In my scratch tree at train 39's freeze (b00a9ee68) with voc-lead's landing fix staged (tree 529f652d), overlaid and checked byte for byte; restored and checked after.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_opening.py b/voc-datalake/scripts/workspaces/migrate_opening.py
index 00542b2a5..7959bd603 100644
--- a/voc-datalake/scripts/workspaces/migrate_opening.py
+++ b/voc-datalake/scripts/workspaces/migrate_opening.py
@@ -242,8 +242,7 @@ def _hold(steps: OpeningSteps, freeze_holder: str, hold_max_seconds: int, guard:
         return _stop(cutover.FREEZE_FOREIGN, STEP_HOLD)
     if not cutover.hold_max_valid(hold_max_seconds):
         return _stop(cutover.HOLD_MAX_TOO_LONG, STEP_HOLD)
-    if not _renewed(guard):
-        return _stop(LOCK_LOST, STEP_HOLD)
+    # the hold's renewal moved after its record  # voc-eval3 break
     held_at = steps.now()
     hold_until = cutover.hold_until_for(held_at.isoformat(), hold_max_seconds)
     # 7.534.00: the alarm at the hold's end first, so no hold stands without it (a schedule left by a record that
@@ -252,6 +251,8 @@ def _hold(steps: OpeningSteps, freeze_holder: str, hold_max_seconds: int, guard:
         return _stop(HOLD_ALARM_NOT_SET, STEP_HOLD)
     if not steps.store.record_hold(freeze_holder, hold_until, held_at.isoformat()):
         return _stop(HOLD_NOT_RECORDED, STEP_HOLD)
+    if not _renewed(guard):  # voc-eval3 break
+        return _stop(LOCK_LOST, STEP_HOLD)  # voc-eval3 break
     return {'status': cutover.m1.READY, 'outcome': HELD, 'freeze_lifted': False, cutover.HOLD_UNTIL: hold_until}
 
 
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
________________ test_a_hold_lost_before_the_record_stops_named ________________
voc-datalake/lambda/shared/test/test_migrate_opening_hold.py:161: in test_a_hold_lost_before_the_record_stops_named
    assert (answer['reason'], answer['stopped_at'], _holding(steps).holds) == ('lock_lost', 'hold', [])
E   AssertionError: assert ('lock_lost',...0:00+00:00')]) == ('lock_lost', 'hold', [])
E     
E     At index 2 diff: [('migration-m3-run555', '2026-12-07T20:30:00+00:00', '2026-12-07T19:30:00+00:00')] != []
E     Use -v to get more diff
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migrate_opening_hold.py::test_a_hold_lost_before_the_record_stops_named
============================== 1 failed in 0.45s ===============================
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

voc-datalake/lambda/shared/test/test_migrate_opening_hold.py .           [100%]

============================== 1 passed in 0.42s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_opening_hold.py .           [100%]

============================== 1 passed in 0.42s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_opening_hold.py .           [100%]

============================== 1 passed in 0.43s ===============================
```

## Reasons

`test_a_hold_lost_before_the_record_stops_named`: as its name says. Real path: M3's hold and resume (scripts/workspaces/migrate_cutover.py, migrate_opening.py), the freeze row's hold reader (shared/migration_freeze.py) and voc-retention's take (jobs/retention/migration_hold.py) over moto's tables, or over the test's recording stores where it says; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by me on its commit (voc-mp-e's 401f94716, voc-lead.md 04:0x), its breaks run again here on the freeze.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): the replayed Break crashed before the test's own assertion (voc-lead 07:46); the test unchanged, its Break refitted by hand to the same rule, red at its own assertion, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 48's freeze (6e6183324): its rewrites moved the entry's digest; replayed once at the sha, its own Break, red at its own assertion. The Break above is the recorded one, replayed; the Red and Green above are this run's.
