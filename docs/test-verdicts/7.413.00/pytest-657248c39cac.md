---
item: 7.413.00
test: voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_recorded.py::test_the_ticks_deployment_scan_is_live_while_it_scans_and_ended_after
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_recorded.py::test_the_ticks_deployment_scan_is_live_while_it_scans_and_ended_after
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 18's frozen tip with its staged landing fixes (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at a2c912d05.

## Break

The deployment's scan runs after its run row is ended, so it scans unseen. (Refitted at train 57, 7.581.00, to the code as route-split slice C1 left it: the same break of the same rule; the same dedent out of the `with`; the line before it is included because the same `return _scan_in(...)` (same indent) also appears under `if workspace is not None:`.)

```diff
--- a/voc-datalake/lambda/jobs/radar_scan/handler.py
+++ b/voc-datalake/lambda/jobs/radar_scan/handler.py
@@ -224,2 +224,2 @@
-            return {'status': 'skipped', 'reason': branch_skip(closed)}
-        return _scan_in(event, context, mode, workspace)
+            return {'status': 'skipped', 'reason': branch_skip(closed)}
+    return _scan_in(event, context, mode, workspace)  # voc-eval2 break
```

## Red

```
____ test_the_ticks_deployment_scan_is_live_while_it_scans_and_ended_after _____
<scratch>/voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_recorded.py:51: in test_the_ticks_deployment_scan_is_live_while_it_scans_and_ended_after
    assert all(counted == {'radar_scan': 1} for counted in seen)
E   assert False
E    +  where False = all(<generator object test_the_ticks_deployment_scan_is_live_while_it_scans_and_ended_after.<locals>.<genexpr> at 0xfbc1682e8e40>)
FAILED <scratch>/voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_recorded.py::test_the_ticks_deployment_scan_is_live_while_it_scans_and_ended_after
============================== 1 failed in 0.44s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_recorded.py::test_the_ticks_deployment_scan_is_live_while_it_scans_and_ended_after
============================== 1 passed in 0.71s ===============================
```

```
============================== 1 passed in 0.42s ===============================
```

```
============================== 1 passed in 0.41s ===============================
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
- **Re-recorded** by voc-eval2/1 at 0ed0a38e1 as 7.413.00, taken for voc-eval3/1 (voc-lead's 03:56, which gave voc-eval2 the entries C1's files move): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree 87e705c5 at ad1817090 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
