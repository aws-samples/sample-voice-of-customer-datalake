---
item: 7.405.00
test: voc-datalake/lambda/shared/test/test_scheduled_runs.py::test_the_row_is_ended_when_the_run_raises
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_scheduled_runs.py::test_the_row_is_ended_when_the_run_raises
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 16's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 43aa2230c.

## Break

A run's end is recorded at its start time, not when it ended.

```diff
diff --git a/voc-datalake/lambda/shared/scheduled_runs.py b/voc-datalake/lambda/shared/scheduled_runs.py
--- a/voc-datalake/lambda/shared/scheduled_runs.py
+++ b/voc-datalake/lambda/shared/scheduled_runs.py
@@ -82,7 +82,7 @@
     try:
         yield
     finally:
-        ended = clock()
+        ended = now
         try:
             aggregates.put_item(Item={**row, 'ended_at': ended.isoformat(),
                                       'ttl': int(ended.timestamp()) + ENDED_TTL_SECONDS})
```

## Red

```
__________________ test_the_row_is_ended_when_the_run_raises ___________________
<scratch>/voc-datalake/lambda/shared/test/test_scheduled_runs.py:97: in test_the_row_is_ended_when_the_run_raises
    assert [row['ended_at'] for row in _rows(table)] == [ENDED.isoformat()]
E   AssertionError: assert ['2026-12-06T14:00:00+00:00'] == ['2026-12-06T14:02:00+00:00']
E     
E     At index 0 diff: '2026-12-06T14:00:00+00:00' != '2026-12-06T14:02:00+00:00'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_scheduled_runs.py::test_the_row_is_ended_when_the_run_raises
============================== 1 failed in 0.89s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_scheduled_runs.py::test_the_row_is_ended_when_the_run_raises
============================== 1 passed in 0.98s ===============================
```

```
============================== 1 passed in 0.55s ===============================
```

```
============================== 1 passed in 0.88s ===============================
```

## Reasons

- **Tests the item.** The row is ended when the run raises.
- **Real path.** The real scheduled-run helper (`lambda/shared/scheduled_runs.py`) and the jobs that use it, against moto or the suite's table doubles; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys, counts and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (a run's end is recorded at its start time, not when it ended), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/245 on voc-lead's train 16 as 7.405.00 (at 43aa2230c, tree 04d61e96), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 18 (at a2c912d05) as 7.405.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.405.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.405.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.405.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree 25d6973d at dd2bfd2a0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's split of train 62's records (12-15 22:32), which gave voc-eval2 the entries train 62 alone moved.
