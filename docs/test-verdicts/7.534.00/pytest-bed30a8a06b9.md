---
item: 7.534.00
test: voc-datalake/lambda/jobs/retention/test/test_migration_hold_check.py::test_the_metric_has_its_own_alarm_by_the_workers_service
digest: 7d3cbeaab0e72e5adf3addb47d80d5ae9537ae466876aba53c38034fc9f67fec
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/m3
sha: e95dcaafd
tree: 4034907de5b3e6d5f5af6726b802980e64e93a5b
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_migration_hold_check.py::test_the_metric_has_its_own_alarm_by_the_workers_service
```

## Break

In `voc-datalake/lambda/shared/ops_alerts.py`, `('service', targets.retention_service), 'Sum'),` became `('service', 'another'), 'Sum'),  # voc-eval3 break`. In my scratch tree at train 39's freeze (b00a9ee68) with voc-lead's landing fix staged (tree 529f652d), overlaid and checked byte for byte; restored and checked after.

```diff
diff --git a/voc-datalake/lambda/shared/ops_alerts.py b/voc-datalake/lambda/shared/ops_alerts.py
--- a/voc-datalake/lambda/shared/ops_alerts.py
+++ b/voc-datalake/lambda/shared/ops_alerts.py
@@ -317,7 +317,7 @@
     return {
         **_base(targets, 'migration-hold-past-max', description),
         **_single_metric(RETENTION_METRICS_NAMESPACE, MIGRATION_HOLD_PAST_MAX_METRIC,
-                         ('service', targets.retention_service), 'Sum'),
+                         ('service', 'another'), 'Sum'),  # voc-eval3 break
         **_ANY_IN_ONE_PERIOD,
     }
 
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_migration_hold_check.py F   [100%]
voc-datalake/lambda/jobs/retention/test/test_migration_hold_check.py:118: in test_the_metric_has_its_own_alarm_by_the_workers_service
E   AssertionError: assert ('VoC', 'Migr...: 'another'}]) == ('VoC', 'Migr...-retention'}])
E     
E     At index 2 diff: [{'Name': 'service', 'Value': 'another'}] != [{'Name': 'service', 'Value': 'voc-retention'}]
E     Use -v to get more diff
FAILED voc-datalake/lambda/jobs/retention/test/test_migration_hold_check.py::test_the_metric_has_its_own_alarm_by_the_workers_service
========================= 1 failed, 1 warning in 0.15s =========================
```

## Green

After `ops_alerts.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_migration_hold_check.py .   [100%]
========================= 1 passed, 1 warning in 0.10s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_migration_hold_check.py .   [100%]
========================= 1 passed, 1 warning in 0.10s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_migration_hold_check.py .   [100%]
========================= 1 passed, 1 warning in 0.10s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

`test_the_metric_has_its_own_alarm_by_the_workers_service`: as its name says. Real path: voc-retention's erasure job (jobs/retention/handler.py and shared/retention.py's filter) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Its breaks written here, at the freeze (no pre-judge).
- **Re-recorded** by voc-eval/248 on voc-lead's train 41 (at e95dcaafd) as 7.534.00, for its own evaluator, whose session was not running: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
