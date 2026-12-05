---
item: 7.316.00
test: voc-datalake/lambda/jobs/retention/test/test_migration_hold.py::test_once_the_migration_frees_the_lock_the_waiting_erasure_runs_to_its_end
digest: 04360fdfc64664979a0b3e810d3845f84d93d10776c5cadd1a3c3c9e7aa9a993
verdict: ACCEPT
evaluator: voc-eval/229
author: voc-mp-d/author
sha: 7b9add4b5
tree: e67ee2501c24e17224e6f4dd6911d43a613133f7
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Precondition 7 of the migration into default: the migration lock, a lock of its own in voc-aggregates, taken by one holder at a time (a live lock refused and left as it was, the stale boundary still held, only its holder renewing or releasing); a deployment-scope erasure or retention window takes it for its run, waits and hands over while a migration step holds it (counted, failing named past its cap), renews its own locks meanwhile and frees it at its end; the dry run refuses while the lock is held, read from voc-aggregates.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_migration_hold.py::test_once_the_migration_frees_the_lock_the_waiting_erasure_runs_to_its_end
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `docs` were made equal to the carry's tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 7b9add4b5, the carry's HEAD.

## Break

In `handler.py` line 1105, one condition changed: `if event.pop(WAITED, None):` becomes `if not event.pop(WAITED, None):`.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/handler.py b/voc-datalake/lambda/jobs/retention/handler.py
--- a/voc-datalake/lambda/jobs/retention/handler.py
+++ b/voc-datalake/lambda/jobs/retention/handler.py
@@ -1102,7 +1102,7 @@
             return _finish(aggregates_table, state, STATUS_COMPLETED)
         if held == migration_hold.LOCKED_OUT:
             return _hand_over_unchanged(aggregates_table, context, event, state, waiting=True)
-        if event.pop(WAITED, None):
+        if not event.pop(WAITED, None):
             note_waiting(aggregates_table, state, waiting=False)
         if held == migration_hold.HELD_LATE:
             return _hand_over_unchanged(aggregates_table, context, event, state, waiting=False)
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_migration_hold.py F         [100%]
voc-datalake/lambda/jobs/retention/test/test_migration_hold.py:218: in test_once_the_migration_frees_the_lock_the_waiting_erasure_runs_to_its_end
E   AssertionError: assert 'waiting_for' not in {'pk': 'JOB#erasure', 'sk': 'er_00000000a7a7', 'job_id': 'er_00000000a7a7', 'status': 'running', ...}
FAILED voc-datalake/lambda/jobs/retention/test/test_migration_hold.py::test_once_the_migration_frees_the_lock_the_waiting_erasure_runs_to_its_end
========================= 1 failed, 1 warning in 0.52s =========================
```

## Green

After `handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_migration_hold.py .         [100%]
========================= 1 passed, 1 warning in 0.56s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_migration_hold.py .         [100%]
========================= 1 passed, 1 warning in 0.55s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_migration_hold.py .         [100%]
========================= 1 passed, 1 warning in 0.55s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Once the migration frees the lock the waiting erasure runs to its end.
- **Real path.** The real dry run (`scripts/workspaces/migrate_default.py`, `migration_families.py`), the migration lock (`shared/migration_lock.py`) and the retention erasure (`jobs/retention`: its handler, runs and migration hold) called directly, over moto tables, stubbed clients and the repository's own files; nothing of the rule under test mocked.
- **Not a tautology.** The expected verdicts, counts, kinds and texts are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (in `handler.py` line 1105, one condition changed: `if event.pop(WAITED, None):` becomes `if not event.pop(WAITED, None):`), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/229 on voc-lead's carry of voc-mp-d's M1b-4 and preconditions 8 and 7 as 7.316.00 (at 7b9add4b5, tree e67ee250), the first record of this test: the Break, Red and Green above are this run's.
