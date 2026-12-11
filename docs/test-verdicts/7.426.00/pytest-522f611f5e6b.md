---
item: 7.426.00
test: voc-datalake/lambda/shared/test/test_migration_schedule_rules.py::test_m1s_schedules_check_passes_them_and_says_why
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_schedule_rules.py::test_m1s_schedules_check_passes_them_and_says_why
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 24's frozen tip (the `tree` above), on Python 3.15.2. Recorded at 78db8383a, for voc-eval2, whose session was not running (voc-lead's ask).

## Break

The trial expiry is listed with the deferred schedules, not apart as having no deployment branch.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_quiet.py b/voc-datalake/scripts/workspaces/migration_quiet.py
--- a/voc-datalake/scripts/workspaces/migration_quiet.py
+++ b/voc-datalake/scripts/workspaces/migration_quiet.py
@@ -394,7 +394,7 @@
 #:   daily window that cannot take it at its start runs nothing, ``skipped: migration_lock``, and a later invocation
 #:   waits): lib/stacks/retention-worker.ts's `RetentionSchedule` inside processing-stack-consolidated.ts's
 #:   `RetentionWorker`. The next day's window covers the windows a skipped one would have (TENETS.md D5 names the delay).
-SCHEDULE_DEFERS: Final[frozenset[str]] = frozenset({'RetentionWorkerRetentionSchedule'})
+SCHEDULE_DEFERS: Final[frozenset[str]] = frozenset({'RetentionWorkerRetentionSchedule', 'TrialExpirySchedule'})
 #: The schedules whose target has no deployment branch at all, so nothing to skip:
 #: - the trial expiry's (lambda/jobs/trial_expiry/handler.py: each tick pauses the platform listing's due trials, each
 #:   a workspace, its forms through the workspace layer; its role reaches the listing and workspaces' own partitions
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_schedule_rules.py F       [100%]
voc-datalake/lambda/shared/test/test_migration_schedule_rules.py:41: in test_m1s_schedules_check_passes_them_and_says_why
E   AssertionError: assert (True, '3 sch...irySchedule)') == (True, '3 sch...irySchedule)')
E     
E     At index 1 diff: '3 schedules, each skipping the deployment or off (deferred by the migration lock: RetentionWorkerRetentionSchedule, TrialExpirySchedule; no deployment branch: TrialExpirySchedule)' != '3 schedules, each skipping the deployment or off (deferred by the migration lock: RetentionWorkerRetentionSchedule; no deployment branch: TrialExpirySchedule)'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migration_schedule_rules.py::test_m1s_schedules_check_passes_them_and_says_why
========================= 1 failed, 1 warning in 0.42s =========================
```

## Green

After `migration_quiet.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_schedule_rules.py .       [100%]
========================= 1 passed, 1 warning in 0.38s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_schedule_rules.py .       [100%]
========================= 1 passed, 1 warning in 0.39s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_schedule_rules.py .       [100%]
========================= 1 passed, 1 warning in 0.39s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** M1s schedules check passes them and says why.
- **Real path.** The real M1 schedules check (migration_quiet.py), the retention window's real handler against moto with the migration lock taken, default as M2 creates it against moto, and the shipped stacks' and handlers' own lines; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys and outcomes are the test's literals, rows read back from moto or the shipped files' own lines, not values the code under test computed.
- **Fails on the break.** With the break (the trial expiry is listed with the deferred schedules, not apart as having no deployment branch), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 24 as 7.426.00 (at 78db8383a, tree fec66c02), for voc-eval2, whose session was not running: the first record of this test. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.426.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.426.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.426.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.426.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
