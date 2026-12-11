---
item: 7.373.00
test: voc-datalake/lambda/shared/test/test_migration_schedule_skips.py::test_each_named_skip_passes_m1s_check[MemoryWorkersMemoryRetentionSchedule]
digest: f39cbb9f16783e92d4271b7dd25c6f5431e396f649a504681ae452770979c09a
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: 688a5a0a4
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

The migration's freeze row and the first scheduled job that skips the deployment's branch while it is set (3h-M3s-1, "The scheduled jobs" in quiescence): each plugin's ingestion tick.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migration_schedule_skips.py::test_each_named_skip_passes_m1s_check[MemoryWorkersMemoryRetentionSchedule]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 11's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 1454d1a9e.

## Break

M1 does not count memory retention's schedule as skipping.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_quiet.py b/voc-datalake/scripts/workspaces/migration_quiet.py
--- a/voc-datalake/scripts/workspaces/migration_quiet.py
+++ b/voc-datalake/scripts/workspaces/migration_quiet.py
@@ -350,7 +350,7 @@
 #:   ``handle_event``, 3h-M3s-6): lib/utils/worker-lambda.ts's `${fnId}Schedule` inside daily-rollups.ts's
 #:   `CostRollupWorker` and `AdoptionRollupWorker`.
 SCHEDULE_SKIPS: Final[frozenset[str]] = frozenset({
-    'RadarScanWorkerRadarScanSchedule', 'MemoryWorkersMemoryScannerSchedule', 'MemoryWorkersMemoryRetentionSchedule',
+    'RadarScanWorkerRadarScanSchedule', 'MemoryWorkersMemoryScannerSchedule',
     'BriefingWorkerDispatchSchedule', 'AgentRuntimeAgentHeartbeatSchedule', 'CostRollupWorkerCostRollupSchedule',
     'AdoptionRollupWorkerAdoptionRollupSchedule',
 })
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_schedule_skips.py F       [100%]
voc-datalake/lambda/shared/test/test_migration_schedule_skips.py:132: in test_each_named_skip_passes_m1s_check
E   AssertionError: assert (False, 'on w...tionSchedule') == (True, '1 sch...yment or off')
E     
E     At index 0 diff: False != True
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migration_schedule_skips.py::test_each_named_skip_passes_m1s_check[MemoryWorkersMemoryRetentionSchedule]
========================= 1 failed, 1 warning in 0.39s =========================
```

## Green

After `migration_quiet.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_schedule_skips.py .       [100%]
========================= 1 passed, 1 warning in 0.35s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_schedule_skips.py .       [100%]
========================= 1 passed, 1 warning in 0.35s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_schedule_skips.py .       [100%]
========================= 1 passed, 1 warning in 0.35s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Each named skip passes m1s check.
- **Real path.** The real freeze read, the ingestion tick (`plugins/_shared/base_ingestor.py`, each plugin's handler) and M1's schedules check (`scripts/workspaces/migration_quiet.py`), against table doubles and the checkout; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, counts and outcomes are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (m1 does not count memory retention's schedule as skipping), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/240 on voc-lead's train 11 as 7.373.00 (at 1454d1a9e, tree a272131c), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/241 on voc-lead's train 12 (at c59e10e5c) as 7.373.00: M3s-4 to M3s-6 extended this file, which moved its digest. The Break, Red and Green above are this run's, the break the earlier verdict's own, applied to the files as they are now.
- **Re-recorded** by voc-eval/243 on voc-lead's train 14 (at 98abe1c11) as 7.373.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 18 (at a2c912d05) as 7.373.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 24 (at 78db8383a) as 7.373.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.373.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.373.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.373.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
