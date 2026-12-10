---
item: 7.534.00
test: voc-datalake/lambda/jobs/retention/test/test_migration_hold_check.py::test_an_event_naming_no_hold_emits_nothing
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_migration_hold_check.py::test_an_event_naming_no_hold_emits_nothing
```

## Break

In `voc-datalake/lambda/jobs/retention/migration_hold.py`, `(nothing)` became `registries.emit(HOLD_PAST_MAX_METRIC, HOLD_PAST_MAX)  # voc-eval3 break`. In my scratch tree at train 39's freeze (b00a9ee68) with voc-lead's landing fix staged (tree 529f652d), overlaid and checked byte for byte; restored and checked after.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/migration_hold.py b/voc-datalake/lambda/jobs/retention/migration_hold.py
--- a/voc-datalake/lambda/jobs/retention/migration_hold.py
+++ b/voc-datalake/lambda/jobs/retention/migration_hold.py
@@ -166,6 +166,7 @@
     since, or the end still ahead). A failed read is counted (``HOLD_UNREAD``), then raises."""
     holder, until = event.get('freeze_holder'), event.get('hold_until')
     if workspaces is None or not isinstance(holder, str) or not isinstance(until, str):
+        registries.emit(HOLD_PAST_MAX_METRIC, HOLD_PAST_MAX)  # voc-eval3 break
         return {'status': 'nothing_to_do'}
     try:
         row = migration_freeze.hold_row(workspaces)
```

## Red

The test file run on this break; its section, red at its own assertion:

```
__________________ test_an_event_naming_no_hold_emits_nothing __________________
voc-datalake/lambda/jobs/retention/test/test_migration_hold_check.py:77: in test_an_event_naming_no_hold_emits_nothing
    assert _emitted(capsys) == []
E   AssertionError: assert [{'_aws': {'T...dPastMax': 1}] == []
E     
E     Left contains 2 more items, first extra item: {'_aws': {'Timestamp': 1796904000793, 'CloudWatchMetrics': [{'Namespace': 'VoC', 'Dimensions': [['service'], ['service...ionHoldPastMax', 'Unit': 'Count'}]}]}, 'service': 'test-voc', 'error_type': 'hold_past_max', 'MigrationHoldPastMax': 1}
E     Use -v to get more diff

FAILED voc-datalake/lambda/jobs/retention/test/test_migration_hold_check.py::test_an_event_naming_no_hold_emits_nothing
========================= 1 failed, 10 passed in 1.09s =========================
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

============================== 1 passed in 0.35s ===============================
```

## Reasons

`test_an_event_naming_no_hold_emits_nothing`: as its name says. Real path: voc-retention's erasure job (jobs/retention/handler.py and shared/retention.py's filter) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Its breaks written here, at the freeze (no pre-judge).
