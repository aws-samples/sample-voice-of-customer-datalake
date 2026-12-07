---
item: 7.413.00
test: voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_recorded.py::test_a_workspaces_own_scan_writes_no_run_row[workspace-tick]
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

```
collected 1 item
voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_recorded.py F   [100%]
voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_recorded.py:88: in test_a_workspaces_own_scan_writes_no_run_row
E   assert [{'pk': 'MIGR...+00:00', ...}] == []
E     
E     Left contains one more item: {'pk': 'MIGRATION#job_runs', 'sk': "radar_scan#<MagicMock name='mock.aws_request_id' id='278114708802256'>#5838683be44be505", 'job': 'radar_scan', 'started_at': '2026-12-07T12:00:00.253051+00:00', ...}
E     Use -v to get more diff
FAILED voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_recorded.py::test_a_workspaces_own_scan_writes_no_run_row[workspace-tick]
========================= 1 failed, 1 warning in 0.37s =========================
```

## Green

After `handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_recorded.py .   [100%]
========================= 1 passed, 1 warning in 0.34s =========================
```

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

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A workspaces own scan writes no run row.
- **Real path.** The real scheduled workers (`lambda/jobs/radar_scan/handler.py`, `lambda/jobs/retention/handler.py`) and the run-row helper (`lambda/shared/scheduled_runs.py`), against the suite's table doubles; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys, counts and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (a workspace's own scan writes a run row as the deployment's does), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 18 as 7.413.00 (at a2c912d05, tree 2886c353), the first record of this test at its landing number: the Break, Red and Green above are this run's.
