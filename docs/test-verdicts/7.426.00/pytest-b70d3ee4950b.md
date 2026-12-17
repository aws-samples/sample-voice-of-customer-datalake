---
item: 7.426.00
test: voc-datalake/lambda/jobs/retention/test/test_retention_deferred_by_migration.py::test_a_daily_window_under_the_migrations_lock_deletes_nothing_and_says_why
digest: a1bd7eeb4de6cbfd19668a70bc2e2bdf86ea91f83ba552578f2ce10add02591c
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-k
sha: ab314f681
tree: 7f93c54a69506de54aa49d11650de9d2bd8c578e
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_retention_deferred_by_migration.py::test_a_daily_window_under_the_migrations_lock_deletes_nothing_and_says_why
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 24's frozen tip (the `tree` above), on Python 3.15.2. Recorded at 78db8383a, for voc-eval2, whose session was not running (voc-lead's ask).

## Break

A daily window that cannot take the migration lock at its start waits and hands over instead of being skipped.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/handler.py b/voc-datalake/lambda/jobs/retention/handler.py
--- a/voc-datalake/lambda/jobs/retention/handler.py
+++ b/voc-datalake/lambda/jobs/retention/handler.py
@@ -1619,7 +1619,7 @@
         # page or record) lets it run that same day
         held = migration_hold.take(aggregates_table, state, _lambda_clock(context), tries=migration_hold.MAX_TRIES,
                                    mark=True, workspaces=tables.get(members.STORE_MEMBERS))
-        if held == migration_hold.LOCKED_OUT and starting_window:
+        if False and held == migration_hold.LOCKED_OUT and starting_window:  # voc-eval break
             # Still held after its tries (a holder that never yields: M3's steps, its hold): skipped, never queued, so
             # no chain of waiting windows bills its sleep or repeats their deletes; the next day's run covers the same
             # windows.
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_retention_deferred_by_migration.py F [100%]
voc-datalake/lambda/jobs/retention/test/test_retention_deferred_by_migration.py:56: in test_a_daily_window_under_the_migrations_lock_deletes_nothing_and_says_why
E   AssertionError: assert 'waiting' == 'completed'
E     
E     - completed
E     + waiting
FAILED voc-datalake/lambda/jobs/retention/test/test_retention_deferred_by_migration.py::test_a_daily_window_under_the_migrations_lock_deletes_nothing_and_says_why
========================= 1 failed, 1 warning in 0.47s =========================
```

## Green

After `handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_retention_deferred_by_migration.py . [100%]
========================= 1 passed, 1 warning in 0.44s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_retention_deferred_by_migration.py . [100%]
========================= 1 passed, 1 warning in 0.44s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_retention_deferred_by_migration.py . [100%]
========================= 1 passed, 1 warning in 0.43s =========================
```

## Reasons

- **Tests the item.** A daily window under the migrations lock deletes nothing and says why.
- **Real path.** The real M1 schedules check (migration_quiet.py), the retention window's real handler against moto with the migration lock taken, default as M2 creates it against moto, and the shipped stacks' and handlers' own lines; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys and outcomes are the test's literals, rows read back from moto or the shipped files' own lines, not values the code under test computed.
- **Fails on the break.** With the break (a daily window that cannot take the migration lock at its start waits and hands over instead of being skipped), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 24 as 7.426.00 (at 78db8383a, tree fec66c02), for voc-eval2, whose session was not running: the first record of this test. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 35's frozen sha (033a5de5f) with voc-lead's landing fix staged (tree 44e0391e), taken for voc-eval (voc-lead's 13:0x ask): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its Break's own changed lines refitted where only their context moved, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval/248 on voc-lead's carry of voc-mp-d's four at ab314f681 (tree 7f93c54a), for its own evaluator, voc-eval3 (voc-lead's 07:20: voc-eval takes its entries): the carry moved this test's digest, and the earlier verdict's Break no longer places on the moved code. The Break above is the same rule re-placed on today's code; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
