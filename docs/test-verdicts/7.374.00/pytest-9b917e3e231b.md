---
item: 7.374.00
test: voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_freeze.py::test_while_frozen_the_tick_starts_each_workspaces_scan_then_skips_the_deployments
digest: 60cb5c7cda04939195c9dddf196e9124692f8de5ea25c44d1ad1e6e5964dc422
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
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

The Radar scan skips the deployment's brands while the migration's freeze is set (3h-M3s-2, "The scheduled jobs" in quiescence); each workspace's scan still runs.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_freeze.py::test_while_frozen_the_tick_starts_each_workspaces_scan_then_skips_the_deployments
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 11's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 1454d1a9e.

## Break

(Refitted to the code as it is now, the same rule: the break's own line, on the code as train 31 left it (its context moved).) The tick scans the deployment's brands while the freeze is set. (Refitted at train 57, 7.581.00, to the code as route-split slice C1 left it: the same break of the same rule; the skip condition now binds `closed` through a walrus (`(closed := _deployment_frozen())`); `if False:` leaves it only in the dead branch.)

```diff
--- a/voc-datalake/lambda/jobs/radar_scan/handler.py
+++ b/voc-datalake/lambda/jobs/radar_scan/handler.py
@@ -221,1 +221,1 @@
-        if mode == 'scheduled' and (closed := _deployment_frozen()):
+        if False:  # voc-eval2 break
```

## Red

```
_ test_while_frozen_the_tick_starts_each_workspaces_scan_then_skips_the_deployments _
<scratch>/voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_freeze.py:70: in test_while_frozen_the_tick_starts_each_workspaces_scan_then_skips_the_deployments
    assert handler.handle_event(dict(TICK), _context()) == FROZEN
E   AssertionError: assert {'mode': 'sch...ries': 6, ...} == {'status': 's...yment_frozen'}
E     
E     Differing items:
E     {'status': 'completed'} != {'status': 'skipped'}
E     Left contains 8 more items:
E     {'added': 1,
E      'brands': 1,
E      'finished_at': '2026-12-13T12:00:00.349941+00:00',...
E     
E     ...Full output truncated, use '-vv' to show
FAILED <scratch>/voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_freeze.py::test_while_frozen_the_tick_starts_each_workspaces_scan_then_skips_the_deployments
============================== 1 failed in 0.45s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_freeze.py::test_while_frozen_the_tick_starts_each_workspaces_scan_then_skips_the_deployments
============================== 1 passed in 0.39s ===============================
```

```
============================== 1 passed in 0.39s ===============================
```

```
============================== 1 passed in 0.40s ===============================
```

## Reasons

- **Tests the item.** While frozen the tick starts each workspaces scan then skips the deployments.
- **Real path.** The real Radar scan handler (`lambda/jobs/radar_scan/handler.py`) over moto, and M1's schedules check; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, counts and outcomes are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (the tick scans the deployment's brands while the freeze is set), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/240 on voc-lead's train 11 as 7.374.00 (at 1454d1a9e, tree a272131c), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 32's frozen sha (07e3d7e4e) with voc-lead's landing fixes staged (tree 5f4804ab), taken for voc-eval (the Mac's 04:22): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval2/1 at 0ed0a38e1 as 7.374.00, taken for voc-eval3/1 (voc-lead's 03:56, which gave voc-eval2 the entries C1's files move): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree 87e705c5 at ad1817090 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
