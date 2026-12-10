---
item: 7.534.00
test: voc-datalake/lambda/shared/test/test_migrate_hold_alarm_runs.py::test_a_resume_whose_lift_failed_keeps_the_alarm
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_hold_alarm_runs.py::test_a_resume_whose_lift_failed_keeps_the_alarm
```

## Break

In `voc-datalake/scripts/workspaces/migrate_cutover.py`, `if result.get('outcome') == RESUMED and result.get('freeze_lifted') is True:` became `if result.get('outcome') == RESUMED:  # voc-eval3 break`. In my scratch tree at train 39's freeze (b00a9ee68) with voc-lead's landing fix staged (tree 529f652d), overlaid and checked byte for byte; restored and checked after.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_cutover.py b/voc-datalake/scripts/workspaces/migrate_cutover.py
--- a/voc-datalake/scripts/workspaces/migrate_cutover.py
+++ b/voc-datalake/scripts/workspaces/migrate_cutover.py
@@ -846,7 +846,7 @@
         # the hold's alarm deleted only once the freeze is lifted (7.534.00): a lift that failed keeps the row, and
         # its alarm with it
         result = lifted(store, holder, work)
-        if result.get('outcome') == RESUMED and result.get('freeze_lifted') is True:
+        if result.get('outcome') == RESUMED:  # voc-eval3 break
             return {**result, **_alarm_deleted(store, str(result.get('freeze_holder')))}
         return result
 
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_______________ test_a_resume_whose_lift_failed_keeps_the_alarm ________________
voc-datalake/lambda/shared/test/test_migrate_hold_alarm_runs.py:123: in test_a_resume_whose_lift_failed_keeps_the_alarm
    assert (report.get('freeze_lifted'), deleted) == (False, [])
E   AssertionError: assert (False, ['mig...-m3-earlier']) == (False, [])
E     
E     At index 1 diff: ['migration-m3-earlier'] != []
E     Use -v to get more diff

FAILED voc-datalake/lambda/shared/test/test_migrate_hold_alarm_runs.py::test_a_resume_whose_lift_failed_keeps_the_alarm
========================= 1 failed, 7 passed in 0.45s ==========================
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

============================== 1 passed in 0.39s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_hold_alarm_runs.py .        [100%]

============================== 1 passed in 0.39s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_hold_alarm_runs.py .        [100%]

============================== 1 passed in 0.39s ===============================
```

## Reasons

The alarm goes only once the freeze is lifted: an opening that said ready but left the row standing (its close not landed) keeps the row, and its alarm with it. Real path: the hold's alarm (scripts/workspaces/migrate_hold_alarm.py, migrate_cutover.py's wiring) over moto's EventBridge Scheduler, and voc-retention's check (jobs/retention/migration_hold.py check_hold) through its handler over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Its breaks written here, at the freeze (no pre-judge).
