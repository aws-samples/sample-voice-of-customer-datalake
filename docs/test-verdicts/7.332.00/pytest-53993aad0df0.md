---
item: 7.332.00
test: voc-datalake/lambda/jobs/retention/test/test_migration_hold.py::test_a_daily_window_that_cannot_take_the_lock_is_skipped_never_queued
digest: e03218266ccbc972a99a28dd782fa20da3d05ba272ce7a1045fb158307a42f45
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

The migration lock's two follow-ups: a running erasure waiting for the migration lock says so in the erasure panel, beside its progress, so it never reads as stopped (the job view carries its row's `waiting_for`); a daily retention window starting makes a single try for the lock and no sleep, and skips when it is held.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_migration_hold.py::test_a_daily_window_that_cannot_take_the_lock_is_skipped_never_queued
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to the train's landing-fixes commit (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 3a35cad73, the train with its landing fixes.

## Break

A daily window starting that cannot take the lock is not skipped: it hands over and waits.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/handler.py b/voc-datalake/lambda/jobs/retention/handler.py
--- a/voc-datalake/lambda/jobs/retention/handler.py
+++ b/voc-datalake/lambda/jobs/retention/handler.py
@@ -1619,7 +1619,7 @@
         # page or record) lets it run that same day
         held = migration_hold.take(aggregates_table, state, _lambda_clock(context),
                                    workspaces=tables.get(members.STORE_MEMBERS))
-        if held == migration_hold.LOCKED_OUT and starting_window:
+        if held == migration_hold.LOCKED_OUT and not starting_window:  # voc-eval break
             # Still held after its tries (a holder that never yields: M3's steps, its hold): skipped, never queued, so
             # no chain of waiting windows bills its sleep or repeats their deletes; the next day's run covers the same
             # windows.
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_migration_hold.py F         [100%]
voc-datalake/lambda/jobs/retention/test/test_migration_hold.py:256: in test_a_daily_window_that_cannot_take_the_lock_is_skipped_never_queued
E   AssertionError: assert 'waiting' == 'completed'
E     
E     - completed
E     + waiting
FAILED voc-datalake/lambda/jobs/retention/test/test_migration_hold.py::test_a_daily_window_that_cannot_take_the_lock_is_skipped_never_queued
========================= 1 failed, 1 warning in 0.49s =========================
```

## Green

After `handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_migration_hold.py .         [100%]
========================= 1 passed, 1 warning in 0.44s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_migration_hold.py .         [100%]
========================= 1 passed, 1 warning in 0.45s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_migration_hold.py .         [100%]
========================= 1 passed, 1 warning in 0.46s =========================
```

## Reasons

- **Tests the item.** A daily window that cannot take the lock is skipped never queued.
- **Real path.** The real retention worker's lock hold (`jobs/retention`) and the settings API's job view; nothing of the rule under test mocked.
- **Not a tautology.** The expected verdicts, counts, keys and texts are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (a daily window starting makes every try (and sleeps between them) instead of a single one), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/231 on voc-lead's train as 7.332.00 (at 3a35cad73, tree 6d50bd37), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/233 on voc-lead's train (7.320.00 to 7.337.01 and its landing fixes, at 4346cfeed): a file it reads changed on the train, which moved its digest. The Break, Red and Green above are this run's, the break the earlier verdict's own, applied to the file as it is now.
- **Re-recorded** by voc-eval/248 on voc-lead's train 18 (at a2c912d05) as 7.332.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval3/1: train 35's frozen sha (033a5de5f) with voc-lead's landing fix staged (tree 44e0391e), taken for voc-eval (voc-lead's 13:0x ask): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47's carry (688a5a0a4): not carried by m3-2-freeze, and its Break's context had moved; the test unchanged, its Break refitted by hand to the same changed line. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval/248 on voc-lead's carry of voc-mp-d's four at ab314f681 (tree 7f93c54a), for its own evaluator, voc-eval3 (voc-lead's 07:20: voc-eval takes its entries): the carry moved this test's digest, and the earlier verdict's Break no longer places on the moved code. The Break above is the same rule re-placed on today's code; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train carry of voc-mp-d's last two (at 387aff953, tree 2bcdc771): train carry of voc-mp-d's last two edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
