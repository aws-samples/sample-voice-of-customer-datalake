---
item: 7.425.00
test: voc-datalake/lambda/shared/test/test_migration_job_runs.py::test_m1s_job_runs_are_a_kind_of_work_that_refuses_while_one_runs
digest: c042048fad5183e6fca2b90553043f61eafbd653236900c282cddff35c7cab07
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-k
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

3h-M1 item 6's last slice: M1 reads the scheduled jobs' run rows, so scheduled_job_runs is no longer one of its declared refusals.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_job_runs.py::test_m1s_job_runs_are_a_kind_of_work_that_refuses_while_one_runs
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 24's frozen tip (the `tree` above), on Python 3.15.2. Recorded at 78db8383a, for voc-eval2, whose session was not running (voc-lead's ask).

## Break

`job_runs` is not one of M1's kinds of work, so a job's run under way never refuses M1.

```diff
--- a/voc-datalake/scripts/workspaces/migration_quiet.py
+++ b/voc-datalake/scripts/workspaces/migration_quiet.py
@@ -96,1 +96,1 @@
-               'reprocess', 'runs', 'executions', 'import_files', 'scheduled_runs', 'job_runs', 'engineering_runs',
+               'reprocess', 'runs', 'executions', 'import_files', 'scheduled_runs', 'engineering_runs',  # voc-eval2 break
```

## Red

```
_______ test_m1s_job_runs_are_a_kind_of_work_that_refuses_while_one_runs _______
<scratch>/voc-datalake/lambda/shared/test/test_migration_job_runs.py:57: in test_m1s_job_runs_are_a_kind_of_work_that_refuses_while_one_runs
    assert 'job_runs' in quiet.WORK
E   AssertionError: assert 'job_runs' in ('jobs', 'agent_runs', 'plans', 'product_extracts', 'product_docs', 'memory_imports', ...)
E    +  where ('jobs', 'agent_runs', 'plans', 'product_extracts', 'product_docs', 'memory_imports', ...) = <module 'migration_quiet' from '<scratch>/voc-datalake/scripts/workspaces/migration_quiet.py'>.WORK
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_job_runs.py::test_m1s_job_runs_are_a_kind_of_work_that_refuses_while_one_runs
============================== 1 failed in 0.47s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_job_runs.py::test_m1s_job_runs_are_a_kind_of_work_that_refuses_while_one_runs
============================== 1 passed in 0.66s ===============================
```

```
============================== 1 passed in 0.76s ===============================
```

```
============================== 1 passed in 0.44s ===============================
```

## Reasons

- **Tests the item.** M1s job runs are a kind of work that refuses while one runs.
- **Real path.** The real M1 reader (shared/scheduled_runs.py live_runs, migration_quiet.py job_runs_live and its work verdict) against moto, and migrate_default.py's declared list as it ships; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys and outcomes are the test's literals, rows read back from moto or the shipped files' own lines, not values the code under test computed.
- **Fails on the break.** With the break (`job_runs` is not one of M1's kinds of work, so a job's run under way never refuses M1), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 24 as 7.425.00 (at 78db8383a, tree fec66c02), for voc-eval2, whose session was not running: the first record of this test. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.425.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.425.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.425.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.425.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Refitted** by voc-eval2/1 at dd2bfd2a0: the Break above is the earlier one's rule on train 62's code (WORK gained 'engineering_runs' and 'voice_sessions'; only 'job_runs' is dropped (line 96)); the earlier diff no longer placed.
- **Judged again** by voc-eval2/1 on tree 25d6973d at dd2bfd2a0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's split of train 62's records (12-15 22:32), which gave voc-eval2 the entries train 62 alone moved.
