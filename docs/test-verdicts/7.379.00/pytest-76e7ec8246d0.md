---
item: 7.379.00
test: voc-datalake/lambda/shared/test/test_migration_schedule_skips.py::test_each_named_skip_passes_m1s_check[AgentRuntimeAgentHeartbeatSchedule]
digest: f2b6f5cd62630c22c0ef25778f83b9d3508e15596d6d7390391d813a996a90c2
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: 0ed0a38e1
tree: 11802946e7cd315e53cf9590c7c39af2622ad15f
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The agents' heartbeat wakes no agent while the migration's freeze is set (3h-M3s-5, "The scheduled jobs" in quiescence): every agent it wakes is the deployment's (a workspace's agents run from 3g3-r…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migration_schedule_skips.py::test_each_named_skip_passes_m1s_check[AgentRuntimeAgentHeartbeatSchedule]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 12's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at c59e10e5c.

## Break

M1 does not count the agents' heartbeat's schedule as skipping.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_quiet.py b/voc-datalake/scripts/workspaces/migration_quiet.py
--- a/voc-datalake/scripts/workspaces/migration_quiet.py
+++ b/voc-datalake/scripts/workspaces/migration_quiet.py
@@ -370,7 +370,7 @@
 #:   `CostRollupWorker` and `AdoptionRollupWorker`.
 SCHEDULE_SKIPS: Final[frozenset[str]] = frozenset({
     'RadarScanWorkerRadarScanSchedule', 'MemoryWorkersMemoryScannerSchedule', 'MemoryWorkersMemoryRetentionSchedule',
-    'BriefingWorkerDispatchSchedule', 'AgentRuntimeAgentHeartbeatSchedule', 'CostRollupWorkerCostRollupSchedule',
+    'BriefingWorkerDispatchSchedule', 'CostRollupWorkerCostRollupSchedule',
     'AdoptionRollupWorkerAdoptionRollupSchedule',
 })
 #: The plugins' folders: each plugin's ingestion tick skips the deployment's branch while frozen
```

## Red

```
__ test_each_named_skip_passes_m1s_check[AgentRuntimeAgentHeartbeatSchedule] ___
<scratch>/voc-datalake/lambda/shared/test/test_migration_schedule_skips.py:135: in test_each_named_skip_passes_m1s_check
    assert quiet.schedules_verdict([quiet.Schedule(name, True)]) == (
E   AssertionError: assert (False, 'on w...beatSchedule') == (True, '1 sch...yment or off')
E     
E     At index 0 diff: False != True
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_schedule_skips.py::test_each_named_skip_passes_m1s_check[AgentRuntimeAgentHeartbeatSchedule]
============================== 1 failed in 0.48s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_schedule_skips.py::test_each_named_skip_passes_m1s_check[AgentRuntimeAgentHeartbeatSchedule]
============================== 1 passed in 0.42s ===============================
```

```
============================== 1 passed in 0.41s ===============================
```

```
============================== 1 passed in 0.42s ===============================
```

## Reasons

- **Tests the item.** Each named skip passes m1s check.
- **Real path.** The real agents' heartbeat (`lambda/agents/heartbeat/handler.py`) with its tables and store as the suite wires them, and M1's schedules check; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, counts and outcomes are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (m1 does not count the agents' heartbeat's schedule as skipping), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/241 on voc-lead's train 12 as 7.379.00 (at c59e10e5c, tree d00f9abe), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/243 on voc-lead's train 14 (at 98abe1c11) as 7.379.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 18 (at a2c912d05) as 7.379.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 24 (at 78db8383a) as 7.379.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.379.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.379.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.379.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree 11802946 at 0ed0a38e1 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 at 0ed0a38e1 as 7.379.00, taken for voc-eval/248 (voc-lead's 03:56, which gave voc-eval2 the entries C1's files move): a later carry edited this test's file or its chain, which moved its digest.
