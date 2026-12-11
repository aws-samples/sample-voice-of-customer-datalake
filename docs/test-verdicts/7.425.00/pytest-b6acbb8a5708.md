---
item: 7.425.00
test: voc-datalake/lambda/shared/test/test_migration_job_runs.py::test_m1s_reader_past_its_cap_is_not_read_never_a_part
digest: 2c318feea12e30301644c45f75f9878270079aeae799a7525d1d3288b37c3d10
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

3h-M1 item 6's last slice: M1 reads the scheduled jobs' run rows, so scheduled_job_runs is no longer one of its declared refusals.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_job_runs.py::test_m1s_reader_past_its_cap_is_not_read_never_a_part
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 24's frozen tip (the `tree` above), on Python 3.15.2. Recorded at 78db8383a, for voc-eval2, whose session was not running (voc-lead's ask).

## Break

Past its cap the reader counts the rows it read, never refusing.

```diff
diff --git a/voc-datalake/lambda/shared/scheduled_runs.py b/voc-datalake/lambda/shared/scheduled_runs.py
--- a/voc-datalake/lambda/shared/scheduled_runs.py
+++ b/voc-datalake/lambda/shared/scheduled_runs.py
@@ -116,7 +116,7 @@
         'ProjectionExpression': '#job, #started, #ends, #ended',
         'ExpressionAttributeNames': {'#job': 'job', '#started': 'started_at', '#ends': 'ends_by',
                                      '#ended': 'ended_at'}}, max_items=max_rows + 1)
-    if len(rows) > max_rows:
+    if False:  # voc-eval break
         raise RowsExceeded(f'more than {max_rows} rows of {RUNS_PARTITION}')
     counted: dict[str, int] = {}
     for item in rows:
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_job_runs.py F             [100%]
voc-datalake/lambda/shared/test/test_migration_job_runs.py:80: in test_m1s_reader_past_its_cap_is_not_read_never_a_part
E   Failed: DID NOT RAISE CapReached
FAILED voc-datalake/lambda/shared/test/test_migration_job_runs.py::test_m1s_reader_past_its_cap_is_not_read_never_a_part
========================= 1 failed, 1 warning in 0.61s =========================
```

## Green

After `scheduled_runs.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_job_runs.py .             [100%]
========================= 1 passed, 1 warning in 0.55s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_job_runs.py .             [100%]
========================= 1 passed, 1 warning in 0.55s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_job_runs.py .             [100%]
========================= 1 passed, 1 warning in 0.55s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** M1s reader past its cap is not read never a part.
- **Real path.** The real M1 reader (shared/scheduled_runs.py live_runs, migration_quiet.py job_runs_live and its work verdict) against moto, and migrate_default.py's declared list as it ships; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys and outcomes are the test's literals, rows read back from moto or the shipped files' own lines, not values the code under test computed.
- **Fails on the break.** With the break (past its cap the reader counts the rows it read, never refusing), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 24 as 7.425.00 (at 78db8383a, tree fec66c02), for voc-eval2, whose session was not running: the first record of this test. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.425.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.425.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.425.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.425.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
