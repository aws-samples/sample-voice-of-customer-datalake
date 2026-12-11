---
item: 7.413.00
test: voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_recorded.py::test_a_workspaces_own_scan_writes_no_run_row[workspace-tick]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_recorded.py::test_a_workspaces_own_scan_writes_no_run_row[workspace-tick]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 18's frozen tip with its staged landing fixes (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at a2c912d05.

## Break

A workspace's own scan writes a run row as the deployment's does.

```diff
diff --git a/voc-datalake/lambda/jobs/radar_scan/handler.py b/voc-datalake/lambda/jobs/radar_scan/handler.py
--- a/voc-datalake/lambda/jobs/radar_scan/handler.py
+++ b/voc-datalake/lambda/jobs/radar_scan/handler.py
@@ -204,7 +204,8 @@
         return {'status': 'refused', 'reason': 'invalid_workspace'}
     mode = 'manual' if event.get('mode') == 'manual' else 'scheduled'
     if workspace is not None:
-        return _scan_in(event, context, mode, workspace)
+        with recorded_run(_tables(AGGREGATES_TABLE)[0], 'radar_scan', context, datetime.now(UTC)):
+            return _scan_in(event, context, mode, workspace)
     if mode == 'scheduled':
         fan_out()
     # The deployment's scan is recorded for the migration (shared/scheduled_runs.py, 3h-M1 item 6): its row is
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_________ test_a_workspaces_own_scan_writes_no_run_row[workspace-tick] _________
voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_recorded.py:88: in test_a_workspaces_own_scan_writes_no_run_row
    assert _rows(_aggregates()) == []
E   assert [{'pk': 'MIGR...+00:00', ...}] == []
E     
E     Left contains one more item: {'pk': 'MIGRATION#job_runs', 'sk': "radar_scan#<MagicMock name='mock.aws_request_id' id='275918799642912'>#60a1f7e846eed947", 'job': 'radar_scan', 'started_at': '2026-12-11T12:00:00.243905+00:00', ...}
E     Use -v to get more diff
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"_log:249","message":"Radar: brand scanned","timestamp":"2026-12-11 12:00:00,260+0000","service":"test-voc","brand":"acme","paid_calls":6,"steps":["news"],"query_types":["en:features","en:launch","en:promotion","en:partnership","en:announcement","en:company_news"],"added":1,"merged":0,"too_old":0,"excluded":0,"by_source":{"web_results":6,"web":1},"by_kind":{"news":1},"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
------------------------------ Captured log call -------------------------------
INFO     test-voc:scan.py:249 Radar: brand scanned
=========================== short test summary info ============================
FAILED voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_recorded.py::test_a_workspaces_own_scan_writes_no_run_row[workspace-tick]
============================== 1 failed in 0.36s ===============================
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

============================== 1 passed in 0.32s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_recorded.py .   [100%]

============================== 1 passed in 0.33s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_recorded.py .   [100%]

============================== 1 passed in 0.32s ===============================
```

## Reasons

- **Tests the item.** A workspaces own scan writes no run row.
- **Real path.** The real scheduled workers (`lambda/jobs/radar_scan/handler.py`, `lambda/jobs/retention/handler.py`) and the run-row helper (`lambda/shared/scheduled_runs.py`), against the suite's table doubles; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys, counts and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (a workspace's own scan writes a run row as the deployment's does), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 18 as 7.413.00 (at a2c912d05, tree 2886c353), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 32's frozen sha (07e3d7e4e) with voc-lead's landing fixes staged (tree 5f4804ab), taken for voc-eval (the Mac's 04:22): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
