---
item: 7.344.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_runs.py::test_the_copy_runs_under_the_lock_and_is_recorded
digest: 22a54df3b5df494331e98af7437fd3dfeb3dc02b127712e7bfcf445d9bb0edec
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: a2c912d05
tree: 2886c3530112abc8f493d8595f39cf73cf6d4630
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_runs.py::test_the_copy_runs_under_the_lock_and_is_recorded
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 4's tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 4346cfeed, train 4's frozen tip.

## Break

In `migrate_copy.py` line 740, one condition changed: `take_lock=lambda holder: migration_lock.take(aggregates, holder, now(), mark=False),` becomes `take_lock=lambda holder: migration_lock.take(aggregates, holder, now(), mark=True),`.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -2453,7 +2453,7 @@
         operator=lambda: m1.s0.applied_by(str(aws.client('sts').get_caller_identity()['Arn'])),
         # A step stops when refused (never tries again), so it never marks the row: it would overwrite the mark of an
         # erasure that waits.
-        take_lock=lambda holder: migration_lock.take(aggregates, holder, now(), mark=False),
+        take_lock=lambda holder: migration_lock.take(aggregates, holder, now(), mark=True),
         release_lock=lambda holder: migration_lock.release(aggregates, holder, now()),
         renew_lock=lambda holder: migration_lock.renew(aggregates, holder, now()),
         create=lambda created_at: create_default(workspaces, created_at),
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_runs.py F              [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_runs.py:167: in test_the_copy_runs_under_the_lock_and_is_recorded
E   AssertionError: assert 'migration-m2-abc123' is None
E    +  where 'migration-m2-abc123' = <function wanted at 0xebc4aad5f270>(dynamodb.Table(name='voc-aggregates'), datetime.datetime(2026, 12, 7, 12, 0, 0, 691936, tzinfo=datetime.timezone.utc))
E    +    where <function wanted at 0xebc4aad5f270> = migration_lock.wanted
E    +    and   dynamodb.Table(name='voc-aggregates') = namespace(store=Store(default_holder=<function store_for.<locals>.<lambda> at 0xebc4abd90bf0>, meta=<function store_fo...SDV4AT', workspaces=dynamodb.Table(name='voc-workspaces'), aggregates=dynamodb.Table(name='voc-aggregates'), tables={}).aggregates
E    +    and   datetime.datetime(2026, 12, 7, 12, 0, 0, 691936, tzinfo=datetime.timezone.utc) = <function utc_now at 0xebc4aaa55fe0>()
E    +      where <function utc_now at 0xebc4aaa55fe0> = <module 'migrate_default' from '<scratch>/voc-datalake/scripts/workspaces/migrate_default.py'>.utc_now
E    +        where <module 'migrate_default' from '<scratch>/voc-datalake/scripts/workspaces/migrate_default.py'> = <module 'migrate_copy' from '<scratch>/voc-datalake/scripts/workspaces/migrate_copy.py'>.m1
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_runs.py::test_the_copy_runs_under_the_lock_and_is_recorded
========================= 1 failed, 1 warning in 0.79s =========================
```

## Green

After `migrate_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_runs.py .              [100%]
========================= 1 passed, 1 warning in 0.74s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_runs.py .              [100%]
========================= 1 passed, 1 warning in 0.78s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_runs.py .              [100%]
========================= 1 passed, 1 warning in 0.73s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The copy runs under the lock and is recorded.
- **Real path.** The real migration scripts (`scripts/workspaces/migrate_copy.py`, `migration_copy.py`, `migration_families.py`), `shared/migration_lock.py`, `shared/platform_workspaces.py` and voc-retention (`jobs/retention`) over moto tables, Cognito stubbed; nothing of the rule under test mocked.
- **Not a tautology.** The expected verdicts, counts, keys and texts are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (in `migrate_copy.py` line 740, one condition changed: `take_lock=lambda holder: migration_lock.take(aggregates, holder, now(), mark=False),` becomes `take_lock=lambda holder: migration_lock.take(aggregates, holder, now(), mark=True),`), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/233 on voc-lead's train 4 as 7.344.00 (at 4346cfeed, tree 4034be68), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/243 on voc-lead's train 14 (at 98abe1c11) as 7.344.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 18 (at a2c912d05) as 7.344.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
