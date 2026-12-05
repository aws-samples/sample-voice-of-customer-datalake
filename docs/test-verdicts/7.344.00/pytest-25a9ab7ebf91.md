---
item: 7.344.00
test: voc-datalake/lambda/shared/test/test_migration_lock.py::test_only_the_holder_renews_or_releases
digest: ed25d6b432cbab3e72f53ebbe1cda6fb0a945a77cc44358f16dcfa7b3dedb826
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_lock.py::test_only_the_holder_renews_or_releases
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 4's tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 4346cfeed, train 4's frozen tip.

## Break

A renewal's holder check always passes: another holder's lock is renewed by anyone.

```diff
diff --git a/voc-datalake/lambda/shared/migration_lock.py b/voc-datalake/lambda/shared/migration_lock.py
--- a/voc-datalake/lambda/shared/migration_lock.py
+++ b/voc-datalake/lambda/shared/migration_lock.py
@@ -142,7 +142,7 @@
     takeover is always seen). Other AWS errors raise."""
     return update_unless_condition_fails(
         table, Key=dict(MIGRATION_LOCK_KEY), UpdateExpression='SET #locked = :now',
-        ConditionExpression='attribute_exists(pk) AND #holder = :me AND attribute_not_exists(#released)',
+        ConditionExpression='attribute_exists(pk) AND (#holder = :me OR #holder <> :me) AND attribute_not_exists(#released)',
         ExpressionAttributeNames={'#locked': _LOCKED_AT, '#holder': _HOLDER, '#released': _RELEASED_AT},
         ExpressionAttributeValues={':now': now.isoformat(), ':me': holder_id})
 
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_lock.py F                 [100%]
voc-datalake/lambda/shared/test/test_migration_lock.py:78: in test_only_the_holder_renews_or_releases
E   AssertionError: assert True is False
E    +  where True = <function renew at 0xf912b6d438a0>(dynamodb.Table(name='voc-aggregates'), 'erasure-run-1', (datetime.datetime(2026, 12, 5, 12, 0, tzinfo=datetime.timezone.utc) + datetime.timedelta(seconds=540)))
E    +    where <function renew at 0xf912b6d438a0> = lock.renew
E    +    and   datetime.timedelta(seconds=540) = timedelta(minutes=9)
FAILED voc-datalake/lambda/shared/test/test_migration_lock.py::test_only_the_holder_renews_or_releases
========================= 1 failed, 1 warning in 0.51s =========================
```

## Green

After `migration_lock.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_lock.py .                 [100%]
========================= 1 passed, 1 warning in 0.49s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_lock.py .                 [100%]
========================= 1 passed, 1 warning in 0.49s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_lock.py .                 [100%]
========================= 1 passed, 1 warning in 0.49s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Only the holder renews or releases.
- **Real path.** The real migration scripts (`scripts/workspaces/migrate_copy.py`, `migration_copy.py`, `migration_families.py`), `shared/migration_lock.py`, `shared/platform_workspaces.py` and voc-retention (`jobs/retention`) over moto tables, Cognito stubbed; nothing of the rule under test mocked.
- **Not a tautology.** The expected verdicts, counts, keys and texts are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (a renewal's holder check always passes: another holder's lock is renewed by anyone), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/233 on voc-lead's train 4 as 7.344.00 (at 4346cfeed, tree 4034be68), the first record of this test: the Break, Red and Green above are this run's.
