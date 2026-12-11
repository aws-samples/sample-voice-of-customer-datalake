---
item: 7.533.00
test: voc-datalake/lambda/shared/test/test_migrate_opening_hold.py::test_a_run_longer_than_the_hold_still_holds_the_whole_hold_after_its_routes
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_opening_hold.py::test_a_run_longer_than_the_hold_still_holds_the_whole_hold_after_its_routes
```

## Break

In `voc-datalake/scripts/workspaces/migrate_opening.py`, `held_at = steps.now()` became `held_at = cutover.migration_freeze.aware_time(str(frozen.get('frozen_at'))) or steps.now()  # voc-eval3 break`. In my scratch tree at train 39's freeze (b00a9ee68) with voc-lead's landing fix staged (tree 529f652d), overlaid and checked byte for byte; restored and checked after.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_opening.py b/voc-datalake/scripts/workspaces/migrate_opening.py
--- a/voc-datalake/scripts/workspaces/migrate_opening.py
+++ b/voc-datalake/scripts/workspaces/migrate_opening.py
@@ -244,7 +244,7 @@
         return _stop(cutover.HOLD_MAX_TOO_LONG, STEP_HOLD)
     if not _renewed(guard):
         return _stop(LOCK_LOST, STEP_HOLD)
-    held_at = steps.now()
+    held_at = cutover.migration_freeze.aware_time(str(frozen.get('frozen_at'))) or steps.now()  # voc-eval3 break
     hold_until = cutover.hold_until_for(held_at.isoformat(), hold_max_seconds)
     # 7.534.00: the alarm at the hold's end first, so no hold stands without it (a schedule left by a record that
     # failed fires, finds no such hold and prints nothing)
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_ test_a_run_longer_than_the_hold_still_holds_the_whole_hold_after_its_routes __
voc-datalake/lambda/shared/test/test_migrate_opening_hold.py:137: in test_a_run_longer_than_the_hold_still_holds_the_whole_hold_after_its_routes
    assert (answer['status'], answer['hold_until']) == ('ready', '2026-12-07T20:00:00+00:00')
E   AssertionError: assert ('ready', '20...:00:00+00:00') == ('ready', '20...:00:00+00:00')
E     
E     At index 1 diff: '2026-12-07T17:00:00+00:00' != '2026-12-07T20:00:00+00:00'
E     Use -v to get more diff
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migrate_opening_hold.py::test_a_run_longer_than_the_hold_still_holds_the_whole_hold_after_its_routes
============================== 1 failed in 0.46s ===============================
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

============================== 1 passed in 0.41s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_opening_hold.py .           [100%]

============================== 1 passed in 0.41s ===============================
```

## Reasons

The decision of 2026-12-10: the hold starts when it is recorded, so a run whose freeze, drain and delta took longer than --hold-max (frozen three hours before) still holds the full --hold-max after its routes. Real path: M3's hold and resume (scripts/workspaces/migrate_cutover.py, migrate_opening.py), the freeze row's hold reader (shared/migration_freeze.py) and voc-retention's take (jobs/retention/migration_hold.py) over moto's tables, or over the test's recording stores where it says; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by me on its commit (voc-mp-e's 401f94716, voc-lead.md 04:0x), its breaks run again here on the freeze.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 48's freeze (6e6183324): its rewrites moved the entry's digest; replayed once at the sha, its own Break, red at its own assertion. The Break above is the recorded one, replayed; the Red and Green above are this run's.
