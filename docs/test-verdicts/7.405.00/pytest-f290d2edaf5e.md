---
item: 7.405.00
test: voc-datalake/lambda/shared/test/test_scheduled_runs.py::test_a_run_is_recorded_live_while_it_runs
digest: 0d8d57c9b1535bb9494acfb7de4df4e233aa39f521bc3763a4d84ee977d8c8b8
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-k/author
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

3h-M1 item 6, part 1: six scheduled jobs record their runs, so the migration can see one already under way when its freeze lands.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_scheduled_runs.py::test_a_run_is_recorded_live_while_it_runs
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 16's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 43aa2230c.

## Break

A run's row names its end time as its start.

```diff
diff --git a/voc-datalake/lambda/shared/scheduled_runs.py b/voc-datalake/lambda/shared/scheduled_runs.py
--- a/voc-datalake/lambda/shared/scheduled_runs.py
+++ b/voc-datalake/lambda/shared/scheduled_runs.py
@@ -77,7 +77,7 @@
     invocations are two rows; ``clock`` tells the end's time."""
     if job not in RECORDED_JOBS:
         raise ValueError(f'{job!r} is not a recorded job (shared/scheduled_runs.py RECORDED_JOBS)')
-    row = {**run_key(job, run_id, nonce()), 'job': job, 'started_at': now.isoformat(), 'ends_by': ends_by.isoformat()}
+    row = {**run_key(job, run_id, nonce()), 'job': job, 'started_at': ends_by.isoformat(), 'ends_by': ends_by.isoformat()}
     aggregates.put_item(Item={**row, 'ttl': int(ends_by.timestamp()) + TTL_MARGIN_SECONDS})
     try:
         yield
```

## Red

```
__________________ test_a_run_is_recorded_live_while_it_runs ___________________
<scratch>/voc-datalake/lambda/shared/test/test_scheduled_runs.py:50: in test_a_run_is_recorded_live_while_it_runs
    assert [(row['sk'], row['job'], row['started_at'], row['ends_by'], 'ended_at' in row) for row in seen] == [
E   AssertionError: assert [('memory_sca...0:00', False)] == [('memory_sca...0:00', False)]
E     
E     At index 0 diff: ('memory_scanner#req-1#n1', 'memory_scanner', '2026-12-06T14:15:00+00:00', '2026-12-06T14:15:00+00:00', False) != ('memory_scanner#req-1#n1', 'memory_scanner', '2026-12-06T14:00:00+00:00', '2026-12-06T14:15:00+00:00', False)
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_scheduled_runs.py::test_a_run_is_recorded_live_while_it_runs
============================== 1 failed in 0.77s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_scheduled_runs.py::test_a_run_is_recorded_live_while_it_runs
============================== 1 passed in 0.76s ===============================
```

```
============================== 1 passed in 0.54s ===============================
```

```
============================== 1 passed in 1.03s ===============================
```

## Reasons

- **Tests the item.** A run is recorded live while it runs.
- **Real path.** The real scheduled-run helper (`lambda/shared/scheduled_runs.py`) and the jobs that use it, against moto or the suite's table doubles; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys, counts and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (a run's row names its end time as its start), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/245 on voc-lead's train 16 as 7.405.00 (at 43aa2230c, tree 04d61e96), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 18 (at a2c912d05) as 7.405.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.405.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.405.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.405.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree 25d6973d at dd2bfd2a0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's split of train 62's records (12-15 22:32), which gave voc-eval2 the entries train 62 alone moved.
