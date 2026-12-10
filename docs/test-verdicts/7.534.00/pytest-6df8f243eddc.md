---
item: 7.534.00
test: voc-datalake/lambda/shared/test/test_migrate_hold_alarm_runs.py::test_an_alarm_an_aws_error_left_is_said_in_the_report
digest: a038ff68c77ed0ca9fc0d58fee8e79a14cfb942685570a68fe97141862186051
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_hold_alarm_runs.py::test_an_alarm_an_aws_error_left_is_said_in_the_report
```

## Break

In `voc-datalake/scripts/workspaces/migrate_cutover.py`, `return {} if store.delete_hold_schedule(freeze_holder) else {'hold_alarm_left': True}` became `store.delete_hold_schedule(freeze_holder); return {}  # voc-eval3 break`. In my scratch tree at train 39's freeze (b00a9ee68) with voc-lead's landing fix staged (tree 529f652d), overlaid and checked byte for byte; restored and checked after.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_cutover.py b/voc-datalake/scripts/workspaces/migrate_cutover.py
--- a/voc-datalake/scripts/workspaces/migrate_cutover.py
+++ b/voc-datalake/scripts/workspaces/migrate_cutover.py
@@ -635,7 +635,8 @@
 def _alarm_deleted(store: Store, freeze_holder: str) -> dict[str, Any]:
     """The hold's alarm deleted once its hold is over (resumed, or unfrozen), for the report: ``hold_alarm_left``
     when an AWS error left it (it fires, finds the hold lifted and prints nothing)."""
-    return {} if store.delete_hold_schedule(freeze_holder) else {'hold_alarm_left': True}
+    store.delete_hold_schedule(freeze_holder)
+    return {}  # voc-eval3 break
 
 
 def _opening_stop_fields(kept: Mapping[str, Any]) -> dict[str, Any]:
```

## Red

The test file run on this break; its section, red at its own assertion:

```
____________ test_an_alarm_an_aws_error_left_is_said_in_the_report _____________
voc-datalake/lambda/shared/test/test_migrate_hold_alarm_runs.py:65: in test_an_alarm_an_aws_error_left_is_said_in_the_report
    assert _resume(script, store, _closing(fake))['hold_alarm_left'] is True
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   KeyError: 'hold_alarm_left'

FAILED voc-datalake/lambda/shared/test/test_migrate_hold_alarm_runs.py::test_an_alarm_an_aws_error_left_is_said_in_the_report
========================= 1 failed, 7 passed in 0.44s ==========================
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

voc-datalake/lambda/shared/test/test_migrate_hold_alarm_runs.py .        [100%]

============================== 1 passed in 0.38s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_hold_alarm_runs.py .        [100%]

============================== 1 passed in 0.38s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_hold_alarm_runs.py .        [100%]

============================== 1 passed in 0.38s ===============================
```

## Reasons

`test_an_alarm_an_aws_error_left_is_said_in_the_report`: as its name says. Real path: the hold's alarm (scripts/workspaces/migrate_hold_alarm.py, migrate_cutover.py's wiring) over moto's EventBridge Scheduler, and voc-retention's check (jobs/retention/migration_hold.py check_hold) through its handler over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Its breaks written here, at the freeze (no pre-judge).
