---
item: 7.534.00
test: voc-datalake/lambda/jobs/retention/test/test_migration_hold_check.py::test_a_freeze_row_of_another_run_emits_nothing
digest: 2cc368696a8f3d00eba5ea44d1ac4d7fcb5761b13dba94f1253ebb637e5d620b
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_migration_hold_check.py::test_a_freeze_row_of_another_run_emits_nothing
```

## Break

In `voc-datalake/lambda/jobs/retention/migration_hold.py`, `if row is None or row.get('holder') != holder or row.get(migration_freeze.HOLD_UNTIL) != until or end is None:` became `if row is None or row.get(migration_freeze.HOLD_UNTIL) != until or end is None:  # voc-eval3 break`. In my scratch tree at train 39's freeze (b00a9ee68) with voc-lead's landing fix staged (tree 529f652d), overlaid and checked byte for byte; restored and checked after.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/migration_hold.py b/voc-datalake/lambda/jobs/retention/migration_hold.py
--- a/voc-datalake/lambda/jobs/retention/migration_hold.py
+++ b/voc-datalake/lambda/jobs/retention/migration_hold.py
@@ -174,7 +174,7 @@
         logger.warning("M3's hold could not be read at its end", extra={'error_type': type(error).__name__})
         raise
     end = migration_freeze.aware_time(until)
-    if row is None or row.get('holder') != holder or row.get(migration_freeze.HOLD_UNTIL) != until or end is None:
+    if row is None or row.get(migration_freeze.HOLD_UNTIL) != until or end is None:  # voc-eval3 break
         return {'status': 'nothing_to_do'}
     if end > now:
         return {'status': 'nothing_to_do'}
```

## Red

The test file run on this break; its section, red at its own assertion:

```
________________ test_a_freeze_row_of_another_run_emits_nothing ________________
voc-datalake/lambda/jobs/retention/test/test_migration_hold_check.py:54: in test_a_freeze_row_of_another_run_emits_nothing
    assert migration_hold.check_hold(aws['workspaces'], _event(), NOW)['status'] == 'nothing_to_do'
E   AssertionError: assert 'hold_past_max' == 'nothing_to_do'
E     
E     - nothing_to_do
E     + hold_past_max

FAILED voc-datalake/lambda/jobs/retention/test/test_migration_hold_check.py::test_a_freeze_row_of_another_run_emits_nothing
========================= 1 failed, 10 passed in 1.00s =========================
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

voc-datalake/lambda/jobs/retention/test/test_migration_hold_check.py .   [100%]

============================== 1 passed in 0.34s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_migration_hold_check.py .   [100%]

============================== 1 passed in 0.34s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_migration_hold_check.py .   [100%]

============================== 1 passed in 0.34s ===============================
```

## Reasons

`test_a_freeze_row_of_another_run_emits_nothing`: as its name says. Real path: voc-retention's erasure job (jobs/retention/handler.py and shared/retention.py's filter) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Its breaks written here, at the freeze (no pre-judge).
