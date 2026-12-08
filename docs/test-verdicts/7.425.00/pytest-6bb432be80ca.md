---
item: 7.425.00
test: voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_each_declared_blocker_is_still_unbuilt
digest: 88bd702a242807ef3d23bed586617bdaffed2b89d571cce92a128160f7b07ade
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-k
sha: f8fa1920e
tree: fd6b01208b4172fbde31b73924fdbfb02c1d65ad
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_each_declared_blocker_is_still_unbuilt
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 24's frozen tip (the `tree` above), on Python 3.15.2. Recorded at 78db8383a, for voc-eval2, whose session was not running (voc-lead's ask).

## Break

`job_runs` is not one of M1's kinds of work, so a job's run under way never refuses M1.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_quiet.py b/voc-datalake/scripts/workspaces/migration_quiet.py
--- a/voc-datalake/scripts/workspaces/migration_quiet.py
+++ b/voc-datalake/scripts/workspaces/migration_quiet.py
@@ -78,7 +78,7 @@
 PLAN_LIVE: Final = ('approved', 'running')
 #: The kinds of work, in the report's order.
 WORK: Final = ('jobs', 'agent_runs', 'plans', 'product_extracts', 'product_docs', 'memory_imports', 'erasures',
-               'reprocess', 'runs', 'executions', 'import_files', 'scheduled_runs', 'job_runs')
+               'reprocess', 'runs', 'executions', 'import_files', 'scheduled_runs')
 
 
 def work_verdict(counts: Mapping[str, int | None]) -> tuple[bool, str]:
```

## Red

```
_________________ test_each_declared_blocker_is_still_unbuilt __________________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_default_script.py:682: in test_each_declared_blocker_is_still_unbuilt
    assert {'scheduled_runs', 'job_runs'} <= set(script.quiet.WORK)
E   AssertionError: assert {'job_runs', 'scheduled_runs'} <= {'agent_runs'...imports', ...}
E     
E     Extra items in the left set:
E     'job_runs'
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_each_declared_blocker_is_still_unbuilt
============================== 1 failed in 0.51s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_each_declared_blocker_is_still_unbuilt
============================== 1 passed in 0.46s ===============================
```

```
============================== 1 passed in 0.43s ===============================
```

```
============================== 1 passed in 0.44s ===============================
```

## Reasons

- **Tests the item.** Each declared blocker is still unbuilt.
- **Real path.** The real M1 reader (shared/scheduled_runs.py live_runs, migration_quiet.py job_runs_live and its work verdict) against moto, and migrate_default.py's declared list as it ships; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys and outcomes are the test's literals, rows read back from moto or the shipped files' own lines, not values the code under test computed.
- **Fails on the break.** With the break (`job_runs` is not one of M1's kinds of work, so a job's run under way never refuses M1), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 24 as 7.425.00 (at 78db8383a, tree fec66c02), for voc-eval2, whose session was not running: the first record of this test. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.425.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.425.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 27 (at a38210c7d) as 7.425.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree fd6b0120 at f8fa1920e (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 28 (at f8fa1920e) as 7.425.00, taken for voc-eval/248 (the Mac's 13:50 split): a later carry edited this test's file or its chain, which moved its digest.
