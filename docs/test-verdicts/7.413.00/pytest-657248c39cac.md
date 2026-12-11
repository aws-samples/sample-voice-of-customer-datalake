---
item: 7.413.00
test: voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_recorded.py::test_the_ticks_deployment_scan_is_live_while_it_scans_and_ended_after
digest: 5690b154698cbe8cb88a9ab72ef341bcb5eff6c5efb8d638b0581091abd83761
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-h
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

3h-M1 item 6 (scheduled_job_runs), the retention window and the Radar scan, on 7.405.00's run rows (lambda/shared/scheduled_runs.py).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_recorded.py::test_the_ticks_deployment_scan_is_live_while_it_scans_and_ended_after
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 18's frozen tip with its staged landing fixes (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at a2c912d05.

## Break

The deployment's scan runs after its run row is ended, so it scans unseen.

```diff
diff --git a/voc-datalake/lambda/jobs/radar_scan/handler.py b/voc-datalake/lambda/jobs/radar_scan/handler.py
--- a/voc-datalake/lambda/jobs/radar_scan/handler.py
+++ b/voc-datalake/lambda/jobs/radar_scan/handler.py
@@ -219,7 +219,7 @@
             logger.info("Radar: the deployment's scan skipped: the migration's freeze is set")
             metrics.add_metric(name='RadarScanDeploymentFrozen', unit=MetricUnit.Count, value=1)
             return {'status': 'skipped', 'reason': 'deployment_frozen'}
-        return _scan_in(event, context, mode, workspace)
+    return _scan_in(event, context, mode, workspace)
 
 
 def _deployment_frozen() -> bool:
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
____ test_the_ticks_deployment_scan_is_live_while_it_scans_and_ended_after _____
voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_recorded.py:51: in test_the_ticks_deployment_scan_is_live_while_it_scans_and_ended_after
    assert all(counted == {'radar_scan': 1} for counted in seen)
E   assert False
E    +  where False = all(<generator object test_the_ticks_deployment_scan_is_live_while_it_scans_and_ended_after.<locals>.<genexpr> at 0xfa09b2f77e60>)
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"_log:249","message":"Radar: brand scanned","timestamp":"2026-12-11 12:00:00,268+0000","service":"test-voc","brand":"acme","paid_calls":6,"steps":["news"],"query_types":["en:features","en:launch","en:promotion","en:partnership","en:announcement","en:company_news"],"added":1,"merged":0,"too_old":0,"excluded":0,"by_source":{"web_results":6,"web":1},"by_kind":{"news":1},"workspace_id":"DEPLOYMENT"}
------------------------------ Captured log call -------------------------------
INFO     test-voc:scan.py:249 Radar: brand scanned
=========================== short test summary info ============================
FAILED voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_recorded.py::test_the_ticks_deployment_scan_is_live_while_it_scans_and_ended_after
============================== 1 failed in 0.37s ===============================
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

voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_recorded.py .   [100%]

============================== 1 passed in 0.35s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_recorded.py .   [100%]

============================== 1 passed in 0.34s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_recorded.py .   [100%]

============================== 1 passed in 0.34s ===============================
```

## Reasons

- **Tests the item.** The ticks deployment scan is live while it scans and ended after.
- **Real path.** The real scheduled workers (`lambda/jobs/radar_scan/handler.py`, `lambda/jobs/retention/handler.py`) and the run-row helper (`lambda/shared/scheduled_runs.py`), against the suite's table doubles; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys, counts and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (the deployment's scan runs after its run row is ended, so it scans unseen), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 18 as 7.413.00 (at a2c912d05, tree 2886c353), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 32's frozen sha (07e3d7e4e) with voc-lead's landing fixes staged (tree 5f4804ab), taken for voc-eval (the Mac's 04:22): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
