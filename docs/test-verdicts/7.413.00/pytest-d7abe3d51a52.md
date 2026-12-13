---
item: 7.413.00
test: voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_recorded.py::test_the_row_is_written_before_the_freeze_is_read_and_a_frozen_tick_ends_it
digest: d8225481d5814c10fe8f5a9b9ca429013c0bfed038e39fd0340e12b699c67360
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-h
sha: 0ed0a38e1
tree: 8bd0371ccd1b2d2b7e3ab17291ca82a846992dc3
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

The Radar tick reads the freeze before its run row is written, so a run that read "not frozen" is unseen until its row is put. (Refitted at train 57, 7.581.00, to the code as route-split slice C1 left it: the same break of the same rule; the same hoisting of the read above recorded_run, now as `closed` so branch_skip(closed) and branch_closed_because(closed) still get the reason.)

```diff
--- a/voc-datalake/lambda/jobs/radar_scan/handler.py
+++ b/voc-datalake/lambda/jobs/radar_scan/handler.py
@@ -219,3 +219,4 @@
-    with recorded_run(aggregates, 'radar_scan', context, datetime.now(UTC)):
-        # After the fan-out, so the workspaces still scan; a read that fails raises (never read as not closed).
-        if mode == 'scheduled' and (closed := _deployment_frozen()):
+    closed = mode == 'scheduled' and _deployment_frozen()  # voc-eval2 break
+    with recorded_run(aggregates, 'radar_scan', context, datetime.now(UTC)):
+        # After the fan-out, so the workspaces still scan; a read that fails raises (never read as not closed).
+        if closed:  # voc-eval2 break
```

## Red

```
_ test_the_row_is_written_before_the_freeze_is_read_and_a_frozen_tick_ends_it __
<scratch>/voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_recorded.py:63: in test_the_row_is_written_before_the_freeze_is_read_and_a_frozen_tick_ends_it
    assert at_read == [{'radar_scan': 1}]  # recorded when the freeze was read
    ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   AssertionError: assert [{}] == [{'radar_scan': 1}]
E     
E     At index 0 diff: {} != {'radar_scan': 1}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_recorded.py::test_the_row_is_written_before_the_freeze_is_read_and_a_frozen_tick_ends_it
============================== 1 failed in 0.57s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_recorded.py::test_the_row_is_written_before_the_freeze_is_read_and_a_frozen_tick_ends_it
============================== 1 passed in 0.37s ===============================
```

```
============================== 1 passed in 0.45s ===============================
```

```
============================== 1 passed in 0.37s ===============================
```

## Reasons

- **Tests the item.** The row is written before the freeze is read and a frozen tick ends it.
- **Real path.** The real scheduled workers (`lambda/jobs/radar_scan/handler.py`, `lambda/jobs/retention/handler.py`) and the run-row helper (`lambda/shared/scheduled_runs.py`), against the suite's table doubles; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys, counts and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (the Radar tick reads the freeze before its run row is written, so a run that read "not frozen" is unseen until its row is put), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 18 as 7.413.00 (at a2c912d05, tree 2886c353), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 32's frozen sha (07e3d7e4e) with voc-lead's landing fixes staged (tree 5f4804ab), taken for voc-eval (the Mac's 04:22): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree 8bd0371c at 0ed0a38e1 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 at 0ed0a38e1 as 7.413.00, taken for voc-eval3/1 (voc-lead's 03:56, which gave voc-eval2 the entries C1's files move): a later carry edited this test's file or its chain, which moved its digest.
