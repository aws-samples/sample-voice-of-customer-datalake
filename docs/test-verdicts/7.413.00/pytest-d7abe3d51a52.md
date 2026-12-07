---
item: 7.413.00
test: voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_recorded.py::test_the_row_is_written_before_the_freeze_is_read_and_a_frozen_tick_ends_it
digest: c8b46c8c02093e0694c5f60806488720be8721014571f54afb5be5f8a7358121
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-h
sha: a2c912d05
tree: 2886c3530112abc8f493d8595f39cf73cf6d4630
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M1 item 6 (scheduled_job_runs), the retention window and the Radar scan, on 7.405.00's run rows (lambda/shared/scheduled_runs.py).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_recorded.py::test_the_row_is_written_before_the_freeze_is_read_and_a_frozen_tick_ends_it
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 18's frozen tip with its staged landing fixes (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at a2c912d05.

## Break

The Radar tick reads the freeze before its run row is written, so a run that read "not frozen" is unseen until its row is put.

```diff
diff --git a/voc-datalake/lambda/jobs/radar_scan/handler.py b/voc-datalake/lambda/jobs/radar_scan/handler.py
--- a/voc-datalake/lambda/jobs/radar_scan/handler.py
+++ b/voc-datalake/lambda/jobs/radar_scan/handler.py
@@ -213,9 +213,10 @@
     # A failed first put raises after the fan-out, as a failed freeze read does (no retry: the next tick, or a re-run,
     # fans out again, and each workspace's scan is held to its own cadence).
     aggregates = _tables(AGGREGATES_TABLE)[0] if AGGREGATES_TABLE else None
+    frozen = mode == 'scheduled' and _deployment_frozen()
     with recorded_run(aggregates, 'radar_scan', context, datetime.now(UTC)):
         # After the fan-out, so the workspaces still scan; a read that fails raises (never read as not frozen).
-        if mode == 'scheduled' and _deployment_frozen():
+        if frozen:
             logger.info("Radar: the deployment's scan skipped: the migration's freeze is set")
             metrics.add_metric(name='RadarScanDeploymentFrozen', unit=MetricUnit.Count, value=1)
             return {'status': 'skipped', 'reason': 'deployment_frozen'}
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_recorded.py F   [100%]
voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_recorded.py:63: in test_the_row_is_written_before_the_freeze_is_read_and_a_frozen_tick_ends_it
E   AssertionError: assert [{}] == [{'radar_scan': 1}]
E     
E     At index 0 diff: {} != {'radar_scan': 1}
E     Use -v to get more diff
FAILED voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_recorded.py::test_the_row_is_written_before_the_freeze_is_read_and_a_frozen_tick_ends_it
========================= 1 failed, 1 warning in 0.36s =========================
```

## Green

After `handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_recorded.py .   [100%]
========================= 1 passed, 1 warning in 0.33s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_recorded.py .   [100%]
========================= 1 passed, 1 warning in 0.33s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_recorded.py .   [100%]
========================= 1 passed, 1 warning in 0.32s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The row is written before the freeze is read and a frozen tick ends it.
- **Real path.** The real scheduled workers (`lambda/jobs/radar_scan/handler.py`, `lambda/jobs/retention/handler.py`) and the run-row helper (`lambda/shared/scheduled_runs.py`), against the suite's table doubles; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys, counts and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (the Radar tick reads the freeze before its run row is written, so a run that read "not frozen" is unseen until its row is put), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 18 as 7.413.00 (at a2c912d05, tree 2886c353), the first record of this test at its landing number: the Break, Red and Green above are this run's.
