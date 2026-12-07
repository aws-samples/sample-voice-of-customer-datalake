---
item: 7.316.00
test: voc-datalake/lambda/jobs/retention/test/test_migration_hold.py::test_an_erasure_takes_the_lock_for_its_run_and_frees_it_at_the_end
digest: cad43e627e1bf8f1d5cc5b1ba475442f8c45ffdd2bdfa5622b452e996f64c8d4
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

Precondition 7 of the migration into default: the migration lock, a lock of its own in voc-aggregates, taken by one holder at a time (a live lock refused and left as it was, the stale boundary still held, only its holder renewing or releasing); a deployment-scope erasure or retention window takes it for its run, waits and hands over while a migration step holds it (counted, failing named past its cap), renews its own locks meanwhile and frees it at its end; the dry run refuses while the lock is held, read from voc-aggregates.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_migration_hold.py::test_an_erasure_takes_the_lock_for_its_run_and_frees_it_at_the_end
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `docs` were made equal to the carry's tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 7b9add4b5, the carry's HEAD.

## Break

In `migration_lock.py` line 91, one condition changed: `if row is None or row.get(_RELEASED_AT):` becomes `if row is None and row.get(_RELEASED_AT):`.

```diff
diff --git a/voc-datalake/lambda/shared/migration_lock.py b/voc-datalake/lambda/shared/migration_lock.py
--- a/voc-datalake/lambda/shared/migration_lock.py
+++ b/voc-datalake/lambda/shared/migration_lock.py
@@ -158,7 +158,7 @@
     """The live holder (unreleased, taken within ``STALE_AFTER``), or None: one strongly consistent GetItem. A failed
     read raises (never read as free)."""
     row = consistent_item(table, MIGRATION_LOCK_KEY, ('pk', _HOLDER, _LOCKED_AT, _RELEASED_AT))
-    if row is None or row.get(_RELEASED_AT):
+    if row is None and row.get(_RELEASED_AT):
         return None
     locked_at, holder_id = row.get(_LOCKED_AT), row.get(_HOLDER)
     if not isinstance(locked_at, str) or locked_at < (now - STALE_AFTER).isoformat():
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_migration_hold.py F         [100%]
voc-datalake/lambda/jobs/retention/test/test_migration_hold.py:174: in test_an_erasure_takes_the_lock_for_its_run_and_frees_it_at_the_end
E   AssertionError: assert 'erasure-0029ec843d37' is None
E    +  where 'erasure-0029ec843d37' = <function holder at 0xfcf63df28eb0>(dynamodb.Table(name='test-aggregates'), datetime.datetime(2026, 12, 7, 12, 0, 0, 371264, tzinfo=datetime.timezone.utc))
E    +    where <function holder at 0xfcf63df28eb0> = migration_lock.holder
E    +    and   datetime.datetime(2026, 12, 7, 12, 0, 0, 371264, tzinfo=datetime.timezone.utc) = <built-in method now of type object at 0xb00216ce2cb8>(datetime.timezone.utc)
E    +      where <built-in method now of type object at 0xb00216ce2cb8> = datetime.now
FAILED voc-datalake/lambda/jobs/retention/test/test_migration_hold.py::test_an_erasure_takes_the_lock_for_its_run_and_frees_it_at_the_end
========================= 1 failed, 1 warning in 0.47s =========================
```

## Green

After `migration_lock.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_migration_hold.py .         [100%]
========================= 1 passed, 1 warning in 0.43s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_migration_hold.py .         [100%]
========================= 1 passed, 1 warning in 0.41s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_migration_hold.py .         [100%]
========================= 1 passed, 1 warning in 0.42s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** An erasure takes the lock for its run and frees it at the end.
- **Real path.** The real dry run (`scripts/workspaces/migrate_default.py`, `migration_families.py`), the migration lock (`shared/migration_lock.py`) and the retention erasure (`jobs/retention`: its handler, runs and migration hold) called directly, over moto tables, stubbed clients and the repository's own files; nothing of the rule under test mocked.
- **Not a tautology.** The expected verdicts, counts, kinds and texts are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (in `migration_lock.py` line 91, one condition changed: `if row is None or row.get(_RELEASED_AT):` becomes `if row is None and row.get(_RELEASED_AT):`), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/229 on voc-lead's carry of voc-mp-d's M1b-4 and preconditions 8 and 7 as 7.316.00 (at 7b9add4b5, tree e67ee250), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/231 on voc-lead's train (7.320.00 to 7.337.01 and its landing fixes, at 3a35cad73): a file it reads changed on the train, which moved its digest. The Break, Red and Green above are this run's, the break the earlier verdict's own, applied to the file as it is now.
- **Re-recorded** by voc-eval/233 on voc-lead's train (7.320.00 to 7.337.01 and its landing fixes, at 4346cfeed): a file it reads changed on the train, which moved its digest. The Break, Red and Green above are this run's, the break the earlier verdict's own, applied to the file as it is now.
- **Re-recorded** by voc-eval/248 on voc-lead's train 18 (at a2c912d05) as 7.316.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 18 (at a2c912d05) as 7.316.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
