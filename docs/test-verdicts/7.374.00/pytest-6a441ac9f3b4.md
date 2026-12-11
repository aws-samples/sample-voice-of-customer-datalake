---
item: 7.374.00
test: voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_freeze.py::test_the_freeze_row_is_the_workspaces_tables_own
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_freeze.py::test_the_freeze_row_is_the_workspaces_tables_own
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 11's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 1454d1a9e.

## Break

The freeze is read from voc-radar, not voc-workspaces.

```diff
diff --git a/voc-datalake/lambda/jobs/radar_scan/handler.py b/voc-datalake/lambda/jobs/radar_scan/handler.py
--- a/voc-datalake/lambda/jobs/radar_scan/handler.py
+++ b/voc-datalake/lambda/jobs/radar_scan/handler.py
@@ -217,7 +217,7 @@
     next tick reads it again."""
     if not WORKSPACES_TABLE:
         raise ConfigurationError("Radar's scheduled tick needs WORKSPACES_TABLE to read the migration's freeze")
-    return deployment_frozen(_tables(WORKSPACES_TABLE)[0])
+    return deployment_frozen(_tables(RADAR_TABLE)[0])
 
 
 def fan_out() -> int:
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_______________ test_the_freeze_row_is_the_workspaces_tables_own _______________
voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_freeze.py:142: in test_the_freeze_row_is_the_workspaces_tables_own
    assert handler.handle_event(dict(TICK), _context())['status'] == 'completed'  # a row elsewhere is no freeze
    ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   AssertionError: assert 'skipped' == 'completed'
E     
E     - completed
E     + skipped
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"handle_event:220","message":"Radar: the deployment's scan skipped: the migration's freeze is set","timestamp":"2026-12-11 12:00:00,248+0000","service":"test-voc","workspace_id":"DEPLOYMENT"}
------------------------------ Captured log call -------------------------------
INFO     test-voc:handler.py:220 Radar: the deployment's scan skipped: the migration's freeze is set
=========================== short test summary info ============================
FAILED voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_freeze.py::test_the_freeze_row_is_the_workspaces_tables_own
============================== 1 failed in 0.34s ===============================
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

## Reasons

- **Tests the item.** The freeze row is the workspaces tables own.
- **Real path.** The real Radar scan handler (`lambda/jobs/radar_scan/handler.py`) over moto, and M1's schedules check; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, counts and outcomes are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (the freeze is read from voc-radar, not voc-workspaces), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/240 on voc-lead's train 11 as 7.374.00 (at 1454d1a9e, tree a272131c), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 32's frozen sha (07e3d7e4e) with voc-lead's landing fixes staged (tree 5f4804ab), taken for voc-eval (the Mac's 04:22): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
