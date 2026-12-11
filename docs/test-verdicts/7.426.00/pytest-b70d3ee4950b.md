---
item: 7.426.00
test: voc-datalake/lambda/jobs/retention/test/test_retention_deferred_by_migration.py::test_a_daily_window_under_the_migrations_lock_deletes_nothing_and_says_why
digest: d40499f7429f430d2deae2800adcef8f8f28d272d7d95ddc6c1d1a13263ac549
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-k
sha: 688a5a0a4dc7564504f96338befcc35e1d51dfd1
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

M3's schedule rule: M1's schedules check no longer refuses on the retention window and the trial expiry, the two schedules of the design's table that need no skip.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_retention_deferred_by_migration.py::test_a_daily_window_under_the_migrations_lock_deletes_nothing_and_says_why
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 24's frozen tip (the `tree` above), on Python 3.15.2. Recorded at 78db8383a, for voc-eval2, whose session was not running (voc-lead's ask).

## Break

(Refitted to the code as it is now, the same rule: the break's own changed lines alone, on the code as this train left it (only their context moved).) A daily window that cannot take the migration lock at its start waits and hands over instead of being skipped.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/handler.py b/voc-datalake/lambda/jobs/retention/handler.py
index dc35dd1a3..e45783a07 100644
--- a/voc-datalake/lambda/jobs/retention/handler.py
+++ b/voc-datalake/lambda/jobs/retention/handler.py
@@ -1517,7 +1517,7 @@ def _run(tables: dict[str, Any], context: Any, event: dict[str, Any], state: dic
         held = migration_hold.take(aggregates_table, state, _lambda_clock(context),
                                    tries=1 if starting_window else migration_hold.MAX_TRIES,
                                    mark=not starting_window, workspaces=tables.get(members.STORE_MEMBERS))
-        if held == migration_hold.LOCKED_OUT and starting_window:
+        if False and held == migration_hold.LOCKED_OUT and starting_window:
             # A daily window that cannot take it at its start is skipped at once, never queued nor slept on: the next
             # day's run covers the same windows, and a chain of waiting windows would bill its sleep and repeat their
             # deletes.
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
__ test_a_daily_window_under_the_migrations_lock_deletes_nothing_and_says_why __
voc-datalake/lambda/jobs/retention/test/test_retention_deferred_by_migration.py:53: in test_a_daily_window_under_the_migrations_lock_deletes_nothing_and_says_why
    assert handler.handle_event({'mode': 'retention'}, worker_context)['status'] == 'completed'
E   AssertionError: assert 'waiting' == 'completed'
E     
E     - completed
E     + waiting
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"take:128","message":"The migration lock is held by another holder","timestamp":"2026-12-11 12:00:00,261+0000","service":"test-voc","mode":"retention","tries":1,"workspace_id":"DEPLOYMENT"}
------------------------------ Captured log call -------------------------------
INFO     test-voc:migration_hold.py:128 The migration lock is held by another holder
=========================== short test summary info ============================
FAILED voc-datalake/lambda/jobs/retention/test/test_retention_deferred_by_migration.py::test_a_daily_window_under_the_migrations_lock_deletes_nothing_and_says_why
============================== 1 failed in 0.41s ===============================
```

## Green

Three runs after restoring (`cmp` equal), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_retention_deferred_by_migration.py . [100%]

============================== 1 passed in 0.38s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_retention_deferred_by_migration.py . [100%]

============================== 1 passed in 0.45s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_retention_deferred_by_migration.py . [100%]

============================== 1 passed in 0.55s ===============================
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
