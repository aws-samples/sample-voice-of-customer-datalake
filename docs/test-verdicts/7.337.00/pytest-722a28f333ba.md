---
item: 7.337.00
test: voc-datalake/lambda/jobs/retention/test/test_radar_workspace_erasure.py::test_a_workspaces_job_bumps_its_own_radar_version_and_never_the_deployments
digest: e3fe21a71def2031d2e367caa68e6c431d08767515b1d4f2780bf152b9f367ed
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-h/author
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

Radar's brand claims R2: voc-retention reaches a workspace's Radar reviews (a deployment's erasure by email and a window every scope's; a job that names a workspace its own only, by its owner list, never a Scan), each workspace's own Radar version bumped; the processor's switch on.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_radar_workspace_erasure.py::test_a_workspaces_job_bumps_its_own_radar_version_and_never_the_deployments
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to the train's landing-fixes commit (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 3a35cad73, the train with its landing fixes.

## Break

Each workspace whose Radar review went bumps the deployment's Radar version, not its own.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/handler.py b/voc-datalake/lambda/jobs/retention/handler.py
--- a/voc-datalake/lambda/jobs/retention/handler.py
+++ b/voc-datalake/lambda/jobs/retention/handler.py
@@ -1372,7 +1372,7 @@
             # Each workspace whose Radar review went: its own Radar version; the deployment's only when one of the
             # deployment's own reviews went (a workspace's job reaches its own reviews only).
             for ws in state.get(RADAR_WORKSPACES) or []:
-                bump_radar_version(tables[STORE_RADAR], scope_from_message({WORKSPACE_FIELD: ws}))
+                bump_radar_version(tables[STORE_RADAR])
             if named is None and _deployment_radar_items(state) > before[3]:
                 bump_radar_version(tables[STORE_RADAR])
 
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_ test_a_workspaces_job_bumps_its_own_radar_version_and_never_the_deployments __
voc-datalake/lambda/jobs/retention/test/test_radar_workspace_erasure.py:211: in test_a_workspaces_job_bumps_its_own_radar_version_and_never_the_deployments
    assert (_version(aws, WS), _version(aws, None), _version(aws, WS_TWO)) == (True, False, False)
E   assert (False, True, False) == (True, False, False)
E     
E     At index 0 diff: False != True
E     Use -v to get more diff
----------------------------- Captured stdout call -----------------------------
{"level":"WARNING","location":"_first_day:165","message":"Workspace erasure Scans voc-feedback: its workspace names no creation time","timestamp":"2026-12-11 12:00:00,318+0000","service":"test-voc","job_id":"er_00000000c0de","workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
------------------------------ Captured log call -------------------------------
WARNING  test-voc:item_walk.py:165 Workspace erasure Scans voc-feedback: its workspace names no creation time
=========================== short test summary info ============================
FAILED voc-datalake/lambda/jobs/retention/test/test_radar_workspace_erasure.py::test_a_workspaces_job_bumps_its_own_radar_version_and_never_the_deployments
============================== 1 failed in 0.47s ===============================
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

voc-datalake/lambda/jobs/retention/test/test_radar_workspace_erasure.py . [100%]

============================== 1 passed in 0.46s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_radar_workspace_erasure.py . [100%]

============================== 1 passed in 0.46s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_radar_workspace_erasure.py . [100%]

============================== 1 passed in 0.44s ===============================
```

## Reasons

- **Tests the item.** A workspaces job bumps its own radar version and never the deployments.
- **Real path.** The real retention worker (`jobs/retention`: its handler, Radar walk and copies) over moto tables and S3; nothing of the rule under test mocked.
- **Not a tautology.** The expected verdicts, counts, keys and texts are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (each workspace whose Radar review went bumps the deployment's Radar version, not its own), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/231 on voc-lead's train as 7.337.00 (at 3a35cad73, tree 6d50bd37), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/232 on voc-lead's train (7.320.00 to 7.337.01 and its landing fixes, at dcf96b117): a file it reads changed on the train, which moved its digest. The Break, Red and Green above are this run's, the break the earlier verdict's own, applied to the file as it is now.
- **Re-recorded** by voc-eval/233 on voc-lead's train (7.320.00 to 7.337.01 and its landing fixes, at 4346cfeed): a file it reads changed on the train, which moved its digest. The Break, Red and Green above are this run's, the break the earlier verdict's own, applied to the file as it is now.
- **Re-recorded** by voc-eval/234 on voc-lead's train (7.320.00 to 7.337.01 and its landing fixes, at 9b4c9ecb6): a file it reads changed on the train, which moved its digest. The Break, Red and Green above are this run's, the break the earlier verdict's own, applied to the file as it is now.
- **Re-recorded** by voc-eval/244 on voc-lead's train 15 (at de1b9b9d9) as 7.337.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 30 (at 5a86bab0d) as 7.337.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval3/1: train 35's frozen sha (033a5de5f) with voc-lead's landing fix staged (tree 44e0391e), taken for voc-eval (voc-lead's 13:0x ask): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
