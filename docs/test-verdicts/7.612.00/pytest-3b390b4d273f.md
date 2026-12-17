---
item: 7.612.00
test: voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py::test_the_job_frees_the_lock_for_a_window_at_the_next_record
digest: e00942d507a66c91d3c119e98b1ad2ea192dc4a87f7f8cd471243e2c29f5bdba
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: 387aff953
tree: 2bcdc771c35a0abd96996227938679cc687bd7ce
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M3, the owner's item 1, release (ii): the operator's command that starts 7.611.00's erase_gone_copies, its docs and M3's runbook step.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py::test_the_job_frees_the_lock_for_a_window_at_the_next_record
```



## Break

A daily window starting does not mark the lock wanted (its tries pass mark=False; since 7.612.00 the handler passes no mark, so the break sits in the one try).

```diff
diff --git a/voc-datalake/lambda/jobs/retention/migration_hold.py b/voc-datalake/lambda/jobs/retention/migration_hold.py
--- a/voc-datalake/lambda/jobs/retention/migration_hold.py
+++ b/voc-datalake/lambda/jobs/retention/migration_hold.py
@@ -95,7 +95,7 @@
     """One try: the lock taken, then, M3's hold standing (read only now, the lock free), freed again and
     ``MigrationLockHeld`` (a hold is no holder of the lock: nothing to mark wanted). A failed read of the row
     frees the lock and raises (fails closed, never read as not held: the job fails, named, and an admin reruns it)."""
-    migration_lock.take(table, holder_id(run), now)   # a refused try marks the lock wanted
+    migration_lock.take(table, holder_id(run), now, mark=not (run.get('mode') == 'retention' and run.get('generation') == 0))  # voc-eval break
     if workspaces is None:
         return
     try:
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py F      [100%]
voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py:996: in test_the_job_frees_the_lock_for_a_window_at_the_next_record
E   AssertionError: assert 'completed' == 'continued'
E     
E     - continued
E     + completed
FAILED voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py::test_the_job_frees_the_lock_for_a_window_at_the_next_record
========================= 1 failed, 1 warning in 0.56s =========================
```

## Green

After `migration_hold.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py .      [100%]
========================= 1 passed, 1 warning in 0.50s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py .      [100%]
========================= 1 passed, 1 warning in 0.49s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py .      [100%]
========================= 1 passed, 1 warning in 0.48s =========================
```

## Reasons

- **Tests the item.** The job frees the lock for a window at the next record.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (a daily window starting does not mark the lock wanted), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's carry of voc-mp-d's four (978e1194f, a41700395, e051a5445, f9beec714) at ab314f681. The break is the one this test was pre-judged on (GO), placed in today's file.
- **Judged again** by voc-eval/248 on voc-lead's carry of voc-mp-d's last two at 387aff953 (tree 2bcdc771): the carry moved this test's digest, and the earlier verdict's Break no longer places (migration_hold.take's mark is gone and the handler passes no tries). The Break above is the same rule re-placed on today's code; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
