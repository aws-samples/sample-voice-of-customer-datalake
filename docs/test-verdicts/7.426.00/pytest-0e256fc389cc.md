---
item: 7.426.00
test: voc-datalake/lambda/shared/test/test_migration_schedule_rules.py::test_each_name_is_its_rules_logical_id_in_the_stacks
digest: bc0912de83accc42b23d92c85d079271608fdc60b61143fb504dc3be872feda6
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-k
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

M3's schedule rule: M1's schedules check no longer refuses on the retention window and the trial expiry, the two schedules of the design's table that need no skip.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_schedule_rules.py::test_each_name_is_its_rules_logical_id_in_the_stacks
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 24's frozen tip (the `tree` above), on Python 3.15.2. Recorded at 78db8383a, for voc-eval2, whose session was not running (voc-lead's ask).

## Break

The retention window's schedule construct is renamed, so its logical id is no longer the one M1 clears.

```diff
diff --git a/voc-datalake/lib/stacks/retention-worker.ts b/voc-datalake/lib/stacks/retention-worker.ts
--- a/voc-datalake/lib/stacks/retention-worker.ts
+++ b/voc-datalake/lib/stacks/retention-worker.ts
@@ -878,7 +878,7 @@
   if (engineeringPolicy) fn.node.addDependency(engineeringPolicy);
 
   createHoldAlarmSchedules(worker, uniqueName, functionName);   // 7.534.00: the alarm at M3's hold's end
-  scheduleWorker(worker, 'RetentionSchedule', fn, uniqueName('voc-retention-schedule'),
+  scheduleWorker(worker, 'RetentionSchedule2', fn, uniqueName('voc-retention-schedule'),
     // 04:15 UTC — after the memory retention run (03:15), off the quarter-hour ticks.
     events.Schedule.cron({ hour: '4', minute: '15' }),
     events.RuleTargetInput.fromObject({ mode: 'retention' }));
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_schedule_rules.py F       [100%]
voc-datalake/lambda/shared/test/test_migration_schedule_rules.py:78: in test_each_name_is_its_rules_logical_id_in_the_stacks
E   assert [('RetentionW...schedule'),")] == []
E     
E     Left contains one more item: ('RetentionWorkerRetentionSchedule', 'stacks/retention-worker.ts', "scheduleWorker(worker, 'RetentionSchedule', fn, uniqueName('voc-retention-schedule'),")
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migration_schedule_rules.py::test_each_name_is_its_rules_logical_id_in_the_stacks
========================= 1 failed, 1 warning in 0.37s =========================
```

## Green

After `retention-worker.ts` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_schedule_rules.py .       [100%]
========================= 1 passed, 1 warning in 0.33s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_schedule_rules.py .       [100%]
========================= 1 passed, 1 warning in 0.33s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_schedule_rules.py .       [100%]
========================= 1 passed, 1 warning in 0.34s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Each name is its rules logical id in the stacks.
- **Real path.** The real M1 schedules check (migration_quiet.py), the retention window's real handler against moto with the migration lock taken, default as M2 creates it against moto, and the shipped stacks' and handlers' own lines; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys and outcomes are the test's literals, rows read back from moto or the shipped files' own lines, not values the code under test computed.
- **Fails on the break.** With the break (the retention window's schedule construct is renamed, so its logical id is no longer the one M1 clears), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 24 as 7.426.00 (at 78db8383a, tree fec66c02), for voc-eval2, whose session was not running: the first record of this test. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.426.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.426.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.426.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
