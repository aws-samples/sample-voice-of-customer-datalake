---
item: 7.374.00
test: voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_freeze.py::test_without_the_freeze_the_tick_fans_out_then_scans_the_deployments_as_before
digest: 7af5b987b8efaf5af217920f7a1749331b3dacfe61b00410bcadd37099b9bbab
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-d/author
sha: 688a5a0a4dc7564504f96338befcc35e1d51dfd1
tree: a543effef35e2650fe5631fe1cc747d900fbf677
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

(Refitted to the code as it is now, the same rule: the break's own line, on the code as train 31 left it (its context moved).) The tick skips the deployment's brands though the freeze is not set.

```diff
diff --git a/voc-datalake/lambda/jobs/radar_scan/handler.py b/voc-datalake/lambda/jobs/radar_scan/handler.py
index 0fb20838b..8abef0d30 100644
--- a/voc-datalake/lambda/jobs/radar_scan/handler.py
+++ b/voc-datalake/lambda/jobs/radar_scan/handler.py
@@ -216,7 +216,7 @@ def handle_event(event: dict[str, Any], context: Any) -> dict[str, Any]:
     aggregates = _tables(AGGREGATES_TABLE)[0] if AGGREGATES_TABLE else None
     with recorded_run(aggregates, 'radar_scan', context, datetime.now(UTC)):
         # After the fan-out, so the workspaces still scan; a read that fails raises (never read as not frozen).
-        if mode == 'scheduled' and _deployment_frozen():
+        if mode == 'scheduled':  # voc-eval3 break
             logger.info("Radar: the deployment's scan skipped: the migration's freeze is set")
             metrics.add_metric(name='RadarScanDeploymentFrozen', unit=MetricUnit.Count, value=1)
             return {'status': 'skipped', 'reason': 'deployment_frozen'}
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_ test_without_the_freeze_the_tick_fans_out_then_scans_the_deployments_as_before _
voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_freeze.py:89: in test_without_the_freeze_the_tick_fans_out_then_scans_the_deployments_as_before
    assert handler.handle_event(dict(TICK), _context())['status'] == 'completed'
E   AssertionError: assert 'skipped' == 'completed'
E     
E     - completed
E     + skipped
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"handle_event:220","message":"Radar: the deployment's scan skipped: the migration's freeze is set","timestamp":"2026-12-11 12:00:00,252+0000","service":"test-voc","workspace_id":"DEPLOYMENT"}
------------------------------ Captured log call -------------------------------
INFO     test-voc:handler.py:220 Radar: the deployment's scan skipped: the migration's freeze is set
=========================== short test summary info ============================
FAILED voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_freeze.py::test_without_the_freeze_the_tick_fans_out_then_scans_the_deployments_as_before
============================== 1 failed in 0.35s ===============================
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

voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_freeze.py .     [100%]

============================== 1 passed in 0.33s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_freeze.py .     [100%]

============================== 1 passed in 0.32s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_freeze.py .     [100%]

============================== 1 passed in 0.33s ===============================
```

## Reasons

- **Tests the item.** Without the freeze the tick fans out then scans the deployments as before.
- **Real path.** The real Radar scan handler (`lambda/jobs/radar_scan/handler.py`) over moto, and M1's schedules check; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, counts and outcomes are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (the tick skips the deployment's brands though the freeze is not set), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/240 on voc-lead's train 11 as 7.374.00 (at 1454d1a9e, tree a272131c), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 32's frozen sha (07e3d7e4e) with voc-lead's landing fixes staged (tree 5f4804ab), taken for voc-eval (the Mac's 04:22): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
