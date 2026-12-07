---
item: 7.373.00
test: voc-datalake/lambda/shared/test/test_migration_schedule_skips.py::test_each_plugins_tick_skips_the_deployment[ScheduleWebscraper]
digest: 24ae80c1608e58347f7f6588b1b307e9c4755e2e907749def73facd967b11353
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: f260f3b6c
tree: cca153431ac931ec58d47cdef2107e3df106acd8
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migration_schedule_skips.py::test_each_plugins_tick_skips_the_deployment[ScheduleWebscraper]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 11's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 1454d1a9e.

## Break

The plugins' ticks are not among M1's default skips.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_quiet.py b/voc-datalake/scripts/workspaces/migration_quiet.py
--- a/voc-datalake/scripts/workspaces/migration_quiet.py
+++ b/voc-datalake/scripts/workspaces/migration_quiet.py
@@ -382,7 +382,7 @@
 def default_skips() -> frozenset[str]:
     """The schedules that skip the deployment's branch while frozen: ``SCHEDULE_SKIPS`` and every plugin's tick
     (``ingest_schedule_names``)."""
-    return SCHEDULE_SKIPS | ingest_schedule_names()
+    return SCHEDULE_SKIPS
 
 
 #: M3's schedule rule for the two schedules of docs/multi-workspace.md's table that need no skip (LOCKSTEP with the
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_schedule_skips.py F       [100%]
voc-datalake/lambda/shared/test/test_migration_schedule_skips.py:54: in test_each_plugins_tick_skips_the_deployment
E   AssertionError: assert 'ScheduleWebscraper' in frozenset({'AdoptionRollupWorkerAdoptionRollupSchedule', 'AgentRuntimeAgentHeartbeatSchedule', 'BriefingWorkerDispatch...ostRollupWorkerCostRollupSchedule', 'MemoryWorkersMemoryRetentionSchedule', 'MemoryWorkersMemoryScannerSchedule', ...})
E    +  where frozenset({'AdoptionRollupWorkerAdoptionRollupSchedule', 'AgentRuntimeAgentHeartbeatSchedule', 'BriefingWorkerDispatch...ostRollupWorkerCostRollupSchedule', 'MemoryWorkersMemoryRetentionSchedule', 'MemoryWorkersMemoryScannerSchedule', ...}) = <function default_skips at 0xffb36eae8a90>()
E    +    where <function default_skips at 0xffb36eae8a90> = <module 'migration_quiet' from '<scratch>/voc-datalake/scripts/workspaces/migration_quiet.py'>.default_skips
FAILED voc-datalake/lambda/shared/test/test_migration_schedule_skips.py::test_each_plugins_tick_skips_the_deployment[ScheduleWebscraper]
========================= 1 failed, 1 warning in 0.37s =========================
```

## Green

After `migration_quiet.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_schedule_skips.py .       [100%]
========================= 1 passed, 1 warning in 0.34s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_schedule_skips.py .       [100%]
========================= 1 passed, 1 warning in 0.34s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_schedule_skips.py .       [100%]
========================= 1 passed, 1 warning in 0.35s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Each plugins tick skips the deployment.
- **Real path.** The real freeze read, the ingestion tick (`plugins/_shared/base_ingestor.py`, each plugin's handler) and M1's schedules check (`scripts/workspaces/migration_quiet.py`), against table doubles and the checkout; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, counts and outcomes are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (the plugins' ticks are not among M1's default skips), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/240 on voc-lead's train 11 as 7.373.00 (at 1454d1a9e, tree a272131c), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/241 on voc-lead's train 12 (at c59e10e5c) as 7.373.00: M3s-4 to M3s-6 extended this file, which moved its digest. The Break, Red and Green above are this run's, the break the earlier verdict's own, applied to the files as they are now.
- **Re-recorded** by voc-eval/243 on voc-lead's train 14 (at 98abe1c11) as 7.373.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 18 (at a2c912d05) as 7.373.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 24 (at 78db8383a) as 7.373.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.373.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
