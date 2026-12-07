---
item: 7.413.00
test: voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_recorded.py::test_the_freeze_read_inside_the_record_is_strongly_consistent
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_recorded.py::test_the_freeze_read_inside_the_record_is_strongly_consistent
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 18's frozen tip with its staged landing fixes (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at a2c912d05.

## Break

The freeze is read eventually consistent, so a freeze M3 just set may be missed.

```diff
diff --git a/voc-datalake/lambda/shared/migration_freeze.py b/voc-datalake/lambda/shared/migration_freeze.py
--- a/voc-datalake/lambda/shared/migration_freeze.py
+++ b/voc-datalake/lambda/shared/migration_freeze.py
@@ -24,6 +24,6 @@
 def deployment_frozen(workspaces: Any) -> bool:
     """Whether M3's freeze row is set: one strongly consistent GetItem of its key, its keys only. A failed read raises
     (never read as not frozen: a job that cannot tell skips nothing silently, it fails and is retried)."""
-    response = workspaces.get_item(Key=dict(FREEZE_KEY), ConsistentRead=True,
+    response = workspaces.get_item(Key=dict(FREEZE_KEY), ConsistentRead=False,
                                    ProjectionExpression=', '.join(FREEZE_READ_ATTRIBUTES))
     return bool(response.get('Item'))
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_recorded.py F   [100%]
voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_recorded.py:150: in test_the_freeze_read_inside_the_record_is_strongly_consistent
E   assert False is True
FAILED voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_recorded.py::test_the_freeze_read_inside_the_record_is_strongly_consistent
========================= 1 failed, 1 warning in 0.36s =========================
```

## Green

After `migration_freeze.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_recorded.py .   [100%]
========================= 1 passed, 1 warning in 0.31s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_recorded.py .   [100%]
========================= 1 passed, 1 warning in 0.31s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_recorded.py .   [100%]
========================= 1 passed, 1 warning in 0.31s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The freeze read inside the record is strongly consistent.
- **Real path.** The real scheduled workers (`lambda/jobs/radar_scan/handler.py`, `lambda/jobs/retention/handler.py`) and the run-row helper (`lambda/shared/scheduled_runs.py`), against the suite's table doubles; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys, counts and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (the freeze is read eventually consistent, so a freeze M3 just set may be missed), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 18 as 7.413.00 (at a2c912d05, tree 2886c353), the first record of this test at its landing number: the Break, Red and Green above are this run's.
