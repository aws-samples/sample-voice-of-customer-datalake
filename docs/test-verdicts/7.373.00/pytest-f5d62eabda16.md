---
item: 7.373.00
test: voc-datalake/lambda/shared/test/test_migration_schedule_skips.py::test_each_plugins_tick_skips_the_deployment[ScheduleWebscraper]
digest: d38b5302088db91f21c76ca7caefc7dd0946b10ce0709f7186d98c608725f866
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: dd2bfd2a0
tree: 25d6973d9e1b3ac29043c2697a8645dc1185b541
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
@@ -423,7 +423,7 @@
 def default_skips() -> frozenset[str]:
     """The schedules that skip the deployment's branch while frozen: ``SCHEDULE_SKIPS`` and every plugin's tick
     (``ingest_schedule_names``)."""
-    return SCHEDULE_SKIPS | ingest_schedule_names()
+    return SCHEDULE_SKIPS
 
 
 #: M3's schedule rule for the two schedules of docs/multi-workspace.md's table that need no skip (LOCKSTEP with the
```

## Red

```
_______ test_each_plugins_tick_skips_the_deployment[ScheduleWebscraper] ________
<scratch>/voc-datalake/lambda/shared/test/test_migration_schedule_skips.py:57: in test_each_plugins_tick_skips_the_deployment
    assert name in quiet.default_skips()
E   AssertionError: assert 'ScheduleWebscraper' in frozenset({'AdoptionRollupWorkerAdoptionRollupSchedule', 'AgentRuntimeAgentHeartbeatSchedule', 'BriefingWorkerDispatch...ostRollupWorkerCostRollupSchedule', 'MemoryWorkersMemoryRetentionSchedule', 'MemoryWorkersMemoryScannerSchedule', ...})
E    +  where frozenset({'AdoptionRollupWorkerAdoptionRollupSchedule', 'AgentRuntimeAgentHeartbeatSchedule', 'BriefingWorkerDispatch...ostRollupWorkerCostRollupSchedule', 'MemoryWorkersMemoryRetentionSchedule', 'MemoryWorkersMemoryScannerSchedule', ...}) = <function default_skips at 0xf9657cb162a0>()
E    +    where <function default_skips at 0xf9657cb162a0> = <module 'migration_quiet' from '<scratch>/voc-datalake/scripts/workspaces/migration_quiet.py'>.default_skips
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_schedule_skips.py::test_each_plugins_tick_skips_the_deployment[ScheduleWebscraper]
============================== 1 failed in 0.70s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_schedule_skips.py::test_each_plugins_tick_skips_the_deployment[ScheduleWebscraper]
============================== 1 passed in 0.67s ===============================
```

```
============================== 1 passed in 0.46s ===============================
```

```
============================== 1 passed in 0.46s ===============================
```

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
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.373.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.373.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 at 0ed0a38e1 as 7.373.00, taken for voc-eval/248 (voc-lead's 03:56, which gave voc-eval2 the entries C1's files move): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree 25d6973d at dd2bfd2a0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
