---
item: 7.426.00
test: voc-datalake/lambda/jobs/retention/test/test_retention_deferred_by_migration.py::test_a_later_invocation_under_the_migrations_lock_waits_and_deletes_nothing
digest: 0d9dfca6e136c14f068173857f5bc1e3d2307bae038dfdeb8c66bf2a78a74ef5
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-k
sha: 78db8383a
tree: fec66c024745b916069af4747e3ebaeb56e71661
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_retention_deferred_by_migration.py::test_a_later_invocation_under_the_migrations_lock_waits_and_deletes_nothing
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 24's frozen tip (the `tree` above), on Python 3.15.2. Recorded at 78db8383a, for voc-eval2, whose session was not running (voc-lead's ask).

## Break

A later invocation that cannot take the migration lock runs anyway instead of waiting.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/handler.py b/voc-datalake/lambda/jobs/retention/handler.py
--- a/voc-datalake/lambda/jobs/retention/handler.py
+++ b/voc-datalake/lambda/jobs/retention/handler.py
@@ -1215,7 +1215,7 @@
             # deletes.
             state['skipped'] = migration_hold.SKIPPED_FOR
             return _finish(aggregates_table, state, STATUS_COMPLETED)
-        if held == migration_hold.LOCKED_OUT:
+        if False:  # voc-eval break
             return _hand_over_unchanged(aggregates_table, context, event, state, waiting=True)
         if event.pop(WAITED, None):
             note_waiting(aggregates_table, state, waiting=False)
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_retention_deferred_by_migration.py F [100%]
voc-datalake/lambda/jobs/retention/test/test_retention_deferred_by_migration.py:66: in test_a_later_invocation_under_the_migrations_lock_waits_and_deletes_nothing
E   AssertionError: assert 'completed' == 'waiting'
E     
E     - waiting
E     + completed
FAILED voc-datalake/lambda/jobs/retention/test/test_retention_deferred_by_migration.py::test_a_later_invocation_under_the_migrations_lock_waits_and_deletes_nothing
========================= 1 failed, 1 warning in 0.57s =========================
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
========================= 1 passed, 1 warning in 0.44s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A later invocation under the migrations lock waits and deletes nothing.
- **Real path.** The real M1 schedules check (migration_quiet.py), the retention window's real handler against moto with the migration lock taken, default as M2 creates it against moto, and the shipped stacks' and handlers' own lines; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys and outcomes are the test's literals, rows read back from moto or the shipped files' own lines, not values the code under test computed.
- **Fails on the break.** With the break (a later invocation that cannot take the migration lock runs anyway instead of waiting), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 24 as 7.426.00 (at 78db8383a, tree fec66c02), for voc-eval2, whose session was not running: the first record of this test. The Break, Red and Green above are this run's.
