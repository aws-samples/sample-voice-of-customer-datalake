---
item: 7.332.00
test: voc-datalake/lambda/jobs/retention/test/test_migration_hold.py::test_a_daily_window_that_cannot_take_the_lock_is_skipped_never_queued
digest: 8a69b18cd4917f6ea306a9a97b3b0114e112ad6393874f87470351a532837507
verdict: ACCEPT
evaluator: voc-eval/231
author: voc-mp-d/author
sha: 3a35cad73
tree: 6d50bd377617f86a683cd066d7f8637b37b34377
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
@@ -1131,7 +1131,7 @@
         starting_window = mode == MODE_RETENTION and state['generation'] == 0
         held = migration_hold.take(aggregates_table, state, _lambda_clock(context),
                                    tries=1 if starting_window else migration_hold.MAX_TRIES)
-        if held == migration_hold.LOCKED_OUT and starting_window:
+        if held == migration_hold.LOCKED_OUT and not starting_window:
             # A daily window that cannot take it at its start is skipped at once, never queued nor slept on: the next
             # day's run covers the same windows, and a chain of waiting windows would bill its sleep and repeat their
             # deletes.
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_migration_hold.py F         [100%]
voc-datalake/lambda/jobs/retention/test/test_migration_hold.py:248: in test_a_daily_window_that_cannot_take_the_lock_is_skipped_never_queued
E   AssertionError: assert 'waiting' == 'completed'
E     
E     - completed
E     + waiting
FAILED voc-datalake/lambda/jobs/retention/test/test_migration_hold.py::test_a_daily_window_that_cannot_take_the_lock_is_skipped_never_queued
========================= 1 failed, 1 warning in 0.39s =========================
```

## Green

After `handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_migration_hold.py .         [100%]
========================= 1 passed, 1 warning in 0.35s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_migration_hold.py .         [100%]
========================= 1 passed, 1 warning in 0.35s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_migration_hold.py .         [100%]
========================= 1 passed, 1 warning in 0.35s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A daily window that cannot take the lock is skipped never queued.
- **Real path.** The real retention worker's lock hold (`jobs/retention`) and the settings API's job view; nothing of the rule under test mocked.
- **Not a tautology.** The expected verdicts, counts, keys and texts are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (a daily window starting makes every try (and sleeps between them) instead of a single one), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/231 on voc-lead's train as 7.332.00 (at 3a35cad73, tree 6d50bd37), the first record of this test: the Break, Red and Green above are this run's.
