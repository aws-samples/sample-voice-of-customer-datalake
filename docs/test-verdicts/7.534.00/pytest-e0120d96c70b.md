---
item: 7.534.00
test: voc-datalake/lambda/shared/test/test_migrate_opening_hold.py::test_a_hold_whose_alarm_is_not_put_stops_before_it_is_recorded
digest: e793b3c0daf1cb87fd4c84f3e1666af2cd08a4d6f045937ad3903adaf4b2d7f1
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-e/m3
sha: b00a9ee685589fdf05ad165fd31be13e3a74c596
tree: 529f652d9b572359259105d12d7c2a484ba15ca2
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M3, the cut-over: the alarm at the hold's end (the design's step 6; decided 2026-12-10). `run --hold` puts one one-time EventBridge Scheduler entry at the hold's end; voc-retention's check raises an alarm only if the hold still stands then. It costs nothing unless a hold outlives its end: then one invocation. The cut-over's `run --apply` and `resume --apply` stay refused.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_opening_hold.py::test_a_hold_whose_alarm_is_not_put_stops_before_it_is_recorded
```

## Break

In `voc-datalake/scripts/workspaces/migrate_opening.py`, `if not steps.store.schedule_hold(freeze_holder, hold_until):` became `if not steps.store.schedule_hold(freeze_holder, hold_until) and False:  # voc-eval3 break`. In my scratch tree at train 39's freeze (b00a9ee68) with voc-lead's landing fix staged (tree 529f652d), overlaid and checked byte for byte; restored and checked after.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_opening.py b/voc-datalake/scripts/workspaces/migrate_opening.py
--- a/voc-datalake/scripts/workspaces/migrate_opening.py
+++ b/voc-datalake/scripts/workspaces/migrate_opening.py
@@ -248,7 +248,7 @@
     hold_until = cutover.hold_until_for(held_at.isoformat(), hold_max_seconds)
     # 7.534.00: the alarm at the hold's end first, so no hold stands without it (a schedule left by a record that
     # failed fires, finds no such hold and prints nothing)
-    if not steps.store.schedule_hold(freeze_holder, hold_until):
+    if not steps.store.schedule_hold(freeze_holder, hold_until) and False:  # voc-eval3 break
         return _stop(HOLD_ALARM_NOT_SET, STEP_HOLD)
     if not steps.store.record_hold(freeze_holder, hold_until, held_at.isoformat()):
         return _stop(HOLD_NOT_RECORDED, STEP_HOLD)
```

## Red

The test file run on this break; its section, red at its own assertion:

```
________ test_a_hold_whose_alarm_is_not_put_stops_before_it_is_recorded ________
voc-datalake/lambda/shared/test/test_migrate_opening_hold.py:194: in test_a_hold_whose_alarm_is_not_put_stops_before_it_is_recorded
    assert (answer['status'], answer['reason'], answer['stopped_at']) == ('refused', 'hold_alarm_not_set', 'hold')
                              ^^^^^^^^^^^^^^^^
E   KeyError: 'reason'

FAILED voc-datalake/lambda/shared/test/test_migrate_opening_hold.py::test_a_hold_whose_alarm_is_not_put_stops_before_it_is_recorded
========================= 1 failed, 12 passed in 0.46s =========================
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

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_opening_hold.py .           [100%]

============================== 1 passed in 0.44s ===============================
```

## Reasons

7.534.00: no hold stands without its alarm at its end. Real path: the hold's alarm (scripts/workspaces/migrate_hold_alarm.py, migrate_cutover.py's wiring) over moto's EventBridge Scheduler, and voc-retention's check (jobs/retention/migration_hold.py check_hold) through its handler over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Its breaks written here, at the freeze (no pre-judge).
