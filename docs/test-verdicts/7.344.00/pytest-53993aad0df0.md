---
item: 7.344.00
test: voc-datalake/lambda/jobs/retention/test/test_migration_hold.py::test_a_daily_window_that_cannot_take_the_lock_is_skipped_never_queued
digest: 25c0c2df91646a06095777c8096cab4753d57ed0c99456757d979f032d5fcca6
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-d/author
sha: 033a5de5f23453198658b1a67e68c0927a683bc3
tree: 44e0391e5d52fc5e99aaeffcb57b573e9ba9d5f9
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
@@ -83,7 +83,7 @@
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

The recorded break replayed on this tree; the test red at its own assertion:

```
____ test_a_daily_window_that_cannot_take_the_lock_is_skipped_never_queued _____
voc-datalake/lambda/jobs/retention/test/test_migration_hold.py:259: in test_a_daily_window_that_cannot_take_the_lock_is_skipped_never_queued
    assert 'wanted_by' not in _lock_row(aws)
E   AssertionError: assert 'wanted_by' not in {'pk': 'MIGRATION#lock', 'sk': 'LOCK', 'job_id': 'migration-m2-page-1', 'locked_at': '2026-12-09T12:00:00.234955+00:00', ...}
E    +  where {'pk': 'MIGRATION#lock', 'sk': 'LOCK', 'job_id': 'migration-m2-page-1', 'locked_at': '2026-12-09T12:00:00.234955+00:00', ...} = _lock_row({'feedback': dynamodb.Table(name='test-feedback'), 'aggregates': dynamodb.Table(name='test-aggregates'), 'radar': dynamodb.Table(name='test-radar'), 'projects': dynamodb.Table(name='test-projects'), ...})
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"take:96","message":"The migration lock is held by another holder","timestamp":"2026-12-09 12:00:00,301+0000","service":"test-voc","mode":"retention","tries":1,"workspace_id":"DEPLOYMENT"}
------------------------------ Captured log call -------------------------------
INFO     test-voc:migration_hold.py:96 The migration lock is held by another holder
=========================== short test summary info ============================
FAILED voc-datalake/lambda/jobs/retention/test/test_migration_hold.py::test_a_daily_window_that_cannot_take_the_lock_is_skipped_never_queued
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

voc-datalake/lambda/jobs/retention/test/test_migration_hold.py .         [100%]

============================== 1 passed in 0.35s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_migration_hold.py .         [100%]

============================== 1 passed in 0.35s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_migration_hold.py .         [100%]

============================== 1 passed in 0.37s ===============================
```

## Reasons

- **Tests the item.** A daily window that cannot take the lock is skipped never queued.
- **Real path.** The real migration scripts (`scripts/workspaces/migrate_copy.py`, `migration_copy.py`, `migration_families.py`), `shared/migration_lock.py`, `shared/platform_workspaces.py` and voc-retention (`jobs/retention`) over moto tables, Cognito stubbed; nothing of the rule under test mocked.
- **Not a tautology.** The expected verdicts, counts, keys and texts are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (in `migration_lock.py` line 85, one condition changed: `if mark:` becomes `if not mark:`), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/233 on voc-lead's train 4 as 7.344.00 (at 4346cfeed, tree 4034be68), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 18 (at a2c912d05) as 7.344.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 18 (at a2c912d05) as 7.344.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval3/1: train 35's frozen sha (033a5de5f) with voc-lead's landing fix staged (tree 44e0391e), taken for voc-eval (voc-lead's 13:0x ask): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
