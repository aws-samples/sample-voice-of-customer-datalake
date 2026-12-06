---
item: 7.374.00
test: voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_freeze.py::test_without_the_freeze_the_tick_fans_out_then_scans_the_deployments_as_before
digest: 5daacfe54715c4652b4a2d3299a45c3639ab1e6b0ef8b423eddeb250890df51e
verdict: ACCEPT
evaluator: voc-eval/240
author: voc-mp-d/author
sha: 1454d1a9e
tree: a272131cb28734abf6d7b950c1aa7d208d682370
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The Radar scan skips the deployment's brands while the migration's freeze is set (3h-M3s-2, "The scheduled jobs" in quiescence); each workspace's scan still runs.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_freeze.py::test_without_the_freeze_the_tick_fans_out_then_scans_the_deployments_as_before
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 11's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 1454d1a9e.

## Break

The tick skips the deployment's brands though the freeze is not set.

```diff
diff --git a/voc-datalake/lambda/jobs/radar_scan/handler.py b/voc-datalake/lambda/jobs/radar_scan/handler.py
--- a/voc-datalake/lambda/jobs/radar_scan/handler.py
+++ b/voc-datalake/lambda/jobs/radar_scan/handler.py
@@ -203,7 +203,7 @@
     if mode == 'scheduled' and workspace is None:
         fan_out()
         # After the fan-out, so the workspaces still scan; a read that fails raises (never read as not frozen).
-        if _deployment_frozen():
+        if True:
             logger.info("Radar: the deployment's scan skipped: the migration's freeze is set")
             metrics.add_metric(name='RadarScanDeploymentFrozen', unit=MetricUnit.Count, value=1)
             return {'status': 'skipped', 'reason': 'deployment_frozen'}
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_freeze.py F     [100%]
voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_freeze.py:89: in test_without_the_freeze_the_tick_fans_out_then_scans_the_deployments_as_before
E   AssertionError: assert 'skipped' == 'completed'
E     
E     - completed
E     + skipped
FAILED voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_freeze.py::test_without_the_freeze_the_tick_fans_out_then_scans_the_deployments_as_before
========================= 1 failed, 1 warning in 0.35s =========================
```

## Green

After `handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_freeze.py .     [100%]
========================= 1 passed, 1 warning in 0.34s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_freeze.py .     [100%]
========================= 1 passed, 1 warning in 0.34s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_freeze.py .     [100%]
========================= 1 passed, 1 warning in 0.34s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Without the freeze the tick fans out then scans the deployments as before.
- **Real path.** The real Radar scan handler (`lambda/jobs/radar_scan/handler.py`) over moto, and M1's schedules check; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, counts and outcomes are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (the tick skips the deployment's brands though the freeze is not set), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/240 on voc-lead's train 11 as 7.374.00 (at 1454d1a9e, tree a272131c), the first record of this test at its landing number: the Break, Red and Green above are this run's.
