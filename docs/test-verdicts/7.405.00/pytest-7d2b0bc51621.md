---
item: 7.405.00
test: voc-datalake/lambda/shared/test/test_scheduled_runs.py::test_m1_places_the_run_rows_as_kept_rows_of_the_deployment
digest: f8b531a5315a90f2c4ee6517649657a82b2baa6d19adddc09e512fa04c2cdafb
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-k/author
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

3h-M1 item 6, part 1: six scheduled jobs record their runs, so the migration can see one already under way when its freeze lands.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_scheduled_runs.py::test_m1_places_the_run_rows_as_kept_rows_of_the_deployment
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 16's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 43aa2230c.

## Break

The runs' partition is one M1 does not place (`MIGRATION#jobs`), and the grant does not name.

```diff
diff --git a/voc-datalake/lambda/shared/scheduled_runs.py b/voc-datalake/lambda/shared/scheduled_runs.py
--- a/voc-datalake/lambda/shared/scheduled_runs.py
+++ b/voc-datalake/lambda/shared/scheduled_runs.py
@@ -34,7 +34,7 @@
 from shared.logging import logger
 
 #: The runs' partition in voc-aggregates.
-RUNS_PARTITION: Final = 'MIGRATION#job_runs'
+RUNS_PARTITION: Final = 'MIGRATION#jobs'
 #: How long after its ``ends_by`` DynamoDB may remove a row never ended (it no longer counts from ``ends_by``).
 TTL_MARGIN_SECONDS: Final = 24 * 3600
 #: How long after its end an ended row is kept (it no longer counts): enough to read what ran last.
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_scheduled_runs.py F                 [100%]
voc-datalake/lambda/shared/test/test_scheduled_runs.py:263: in test_m1_places_the_run_rows_as_kept_rows_of_the_deployment
E   AssertionError: assert (('unplaced',...alse), 'kept') == (('migration_...alse), 'kept')
E     
E     At index 0 diff: ('unplaced', 'unplaced', False) != ('migration_job_runs', 'kept', False)
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_scheduled_runs.py::test_m1_places_the_run_rows_as_kept_rows_of_the_deployment
========================= 1 failed, 1 warning in 0.39s =========================
```

## Green

After `scheduled_runs.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_scheduled_runs.py .                 [100%]
========================= 1 passed, 1 warning in 0.36s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_scheduled_runs.py .                 [100%]
========================= 1 passed, 1 warning in 0.38s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_scheduled_runs.py .                 [100%]
========================= 1 passed, 1 warning in 0.37s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** M1 places the run rows as kept rows of the deployment.
- **Real path.** The real scheduled-run helper (`lambda/shared/scheduled_runs.py`) and the jobs that use it, against moto or the suite's table doubles; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys, counts and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (the runs' partition is one M1 does not place (`MIGRATION#jobs`), and the grant does not name), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/245 on voc-lead's train 16 as 7.405.00 (at 43aa2230c, tree 04d61e96), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 18 (at a2c912d05) as 7.405.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.405.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.405.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.405.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
