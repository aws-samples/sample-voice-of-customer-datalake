---
item: 7.374.00
test: voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_freeze.py::test_the_freeze_is_read_after_the_fan_out_from_voc_workspaces
digest: 5daacfe54715c4652b4a2d3299a45c3639ab1e6b0ef8b423eddeb250890df51e
verdict: ACCEPT
evaluator: voc-eval/240
author: voc-mp-d/author
sha: 1454d1a9e
tree: a272131cb28734abf6d7b950c1aa7d208d682370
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_freeze.py::test_the_freeze_is_read_after_the_fan_out_from_voc_workspaces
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

```
collected 1 item
voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_freeze.py F     [100%]
voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_freeze.py:105: in test_the_freeze_is_read_after_the_fan_out_from_voc_workspaces
E   AssertionError: assert 'radar' == 'workspaces'
E     
E     - workspaces
E     + radar
FAILED voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_freeze.py::test_the_freeze_is_read_after_the_fan_out_from_voc_workspaces
========================= 1 failed, 1 warning in 0.35s =========================
```

## Green

After `handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_freeze.py .     [100%]
========================= 1 passed, 1 warning in 0.32s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_freeze.py .     [100%]
========================= 1 passed, 1 warning in 0.31s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_freeze.py .     [100%]
========================= 1 passed, 1 warning in 0.32s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The freeze is read after the fan out from voc workspaces.
- **Real path.** The real Radar scan handler (`lambda/jobs/radar_scan/handler.py`) over moto, and M1's schedules check; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, counts and outcomes are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (the freeze is read from voc-radar, not voc-workspaces), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/240 on voc-lead's train 11 as 7.374.00 (at 1454d1a9e, tree a272131c), the first record of this test at its landing number: the Break, Red and Green above are this run's.
