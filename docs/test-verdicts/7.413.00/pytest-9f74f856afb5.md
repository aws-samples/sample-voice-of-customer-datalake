---
item: 7.413.00
test: voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_recorded.py::test_a_workspaces_own_scan_writes_no_run_row[workspace-tick]
digest: 4bcf7df8d43acc914825e87127ea674a67f17ecc52de61ba0980e7f76a5476ab
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-h
sha: ad1817090
tree: 87e705c50b340f4664233ffac52dda7db33f68ae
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
@@ -207,7 +207,8 @@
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
_________ test_a_workspaces_own_scan_writes_no_run_row[workspace-tick] _________
<scratch>/voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_recorded.py:88: in test_a_workspaces_own_scan_writes_no_run_row
    assert _rows(_aggregates()) == []
E   assert [{'pk': 'MIGR...+00:00', ...}] == []
E     
E     Left contains one more item: {'pk': 'MIGRATION#job_runs', 'sk': "radar_scan#<MagicMock name='mock.aws_request_id' id='264925608847280'>#eb4b5da6b861389c", 'job': 'radar_scan', 'started_at': '2026-12-13T12:00:00.320583+00:00', ...}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_recorded.py::test_a_workspaces_own_scan_writes_no_run_row[workspace-tick]
============================== 1 failed in 0.43s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_recorded.py::test_a_workspaces_own_scan_writes_no_run_row[workspace-tick]
============================== 1 passed in 0.44s ===============================
```

```
============================== 1 passed in 0.40s ===============================
```

```
============================== 1 passed in 0.40s ===============================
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
- **Re-recorded** by voc-eval2/1 at 0ed0a38e1 as 7.413.00, taken for voc-eval3/1 (voc-lead's 03:56, which gave voc-eval2 the entries C1's files move): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree 87e705c5 at ad1817090 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
