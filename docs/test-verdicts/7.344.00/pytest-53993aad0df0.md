---
item: 7.344.00
test: voc-datalake/lambda/jobs/retention/test/test_migration_hold.py::test_a_daily_window_that_cannot_take_the_lock_is_skipped_never_queued
digest: e7698523c81907cf14e3ac5b4ebd75126a9dc36356b23bb0bf0839308baad751
verdict: ACCEPT
evaluator: voc-eval/233
author: voc-mp-d/author
sha: 4346cfeed
tree: 4034be6836e93bdde0a79e1838789f149f58a2bf
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The migration's last two follow-ups: the lock held per page, and the checkpoint's design text.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_migration_hold.py::test_a_daily_window_that_cannot_take_the_lock_is_skipped_never_queued
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 4's tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 4346cfeed, train 4's frozen tip.

## Break

In `migration_lock.py` line 85, one condition changed: `if mark:` becomes `if not mark:`.

```diff
diff --git a/voc-datalake/lambda/shared/migration_lock.py b/voc-datalake/lambda/shared/migration_lock.py
--- a/voc-datalake/lambda/shared/migration_lock.py
+++ b/voc-datalake/lambda/shared/migration_lock.py
@@ -82,7 +82,7 @@
             ReturnValues='ALL_OLD')
     except ClientError as error:
         if is_conditional_check_failure(error):
-            if mark:
+            if not mark:
                 _mark_wanted(table, holder_id, now)
             raise MigrationLockHeld from error
         raise
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_migration_hold.py F         [100%]
voc-datalake/lambda/jobs/retention/test/test_migration_hold.py:257: in test_a_daily_window_that_cannot_take_the_lock_is_skipped_never_queued
E   AssertionError: assert 'wanted_by' not in {'pk': 'MIGRATION#lock', 'sk': 'LOCK', 'job_id': 'migration-m2-page-1', 'locked_at': '2026-12-05T12:00:00.282510+00:00', ...}
E    +  where {'pk': 'MIGRATION#lock', 'sk': 'LOCK', 'job_id': 'migration-m2-page-1', 'locked_at': '2026-12-05T12:00:00.282510+00:00', ...} = _lock_row({'feedback': dynamodb.Table(name='test-feedback'), 'aggregates': dynamodb.Table(name='test-aggregates'), 'radar': dynamodb.Table(name='test-radar'), 'projects': dynamodb.Table(name='test-projects'), ...})
FAILED voc-datalake/lambda/jobs/retention/test/test_migration_hold.py::test_a_daily_window_that_cannot_take_the_lock_is_skipped_never_queued
========================= 1 failed, 1 warning in 0.40s =========================
```

## Green

After `migration_lock.py` was copied back and compared byte-identical:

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
- **Real path.** The real migration scripts (`scripts/workspaces/migrate_copy.py`, `migration_copy.py`, `migration_families.py`), `shared/migration_lock.py`, `shared/platform_workspaces.py` and voc-retention (`jobs/retention`) over moto tables, Cognito stubbed; nothing of the rule under test mocked.
- **Not a tautology.** The expected verdicts, counts, keys and texts are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (in `migration_lock.py` line 85, one condition changed: `if mark:` becomes `if not mark:`), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/233 on voc-lead's train 4 as 7.344.00 (at 4346cfeed, tree 4034be68), the first record of this test: the Break, Red and Green above are this run's.
