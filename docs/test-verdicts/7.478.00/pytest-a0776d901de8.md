---
item: 7.478.00
test: voc-datalake/lambda/shared/test/test_migration_processed_expiry.py::test_a_copy_is_due_at_its_sources_own_expiry_as_s3_rounds_it[2026-09-01T10:30:00+00:00-2026-12-01T00:00:00+00:00]
digest: d84b138387d9bc431887c807cb6f00da97fdf8abd8560ea9798d7dffa524f6f3
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-h
sha: dd2bfd2a0
tree: 25d6973d9e1b3ac29043c2697a8645dc1185b541
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M4, option C part 2 (the owner's 12-08 decision; voc-lead's 18:46 (b)): `expire_processed.py
expire-processed [--apply]` deletes each of default's processed copies on its source's own date (90 days, at the next
day's midnight UTC). Opening checks by name before any write; each copy judged by a HEAD (due, waiting, unstamped,
malformed); a due copy deleted as the bucket's rule deletes (a delete marker, only while the version read is current,
an upload landed in between never hidden), under one hold of the migration lock per page with a due copy; each delete's
contentless record pending before and deleted or changed after; a refusal or an AWS fault stops by name with its
counts; a completed apply settles the records a stop left pending as `not_current`; an applied run recorded with its
operator.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migration_processed_expiry.py::test_a_copy_is_due_at_its_sources_own_expiry_as_s3_rounds_it[2026-09-01T10:30:00+00:00-2026-12-01T00:00:00+00:00]'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's staged train 31 tree (25b4f4f77: 698db5706 with its landing fixes), nothing else unstaged. `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

A copy falls due at the same day's midnight, not the next day's as S3 rounds.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_processed_expiry.py b/voc-datalake/scripts/workspaces/migration_processed_expiry.py
--- a/voc-datalake/scripts/workspaces/migration_processed_expiry.py
+++ b/voc-datalake/scripts/workspaces/migration_processed_expiry.py
@@ -61,7 +61,7 @@
     if uploaded.tzinfo is None:
         raise ValueError('a stamp names its offset')
     at = (uploaded + timedelta(days=EXPIRY_DAYS)).astimezone(UTC)
-    return at.replace(hour=0, minute=0, second=0, microsecond=0) + timedelta(days=1)
+    return at.replace(hour=0, minute=0, second=0, microsecond=0)
 
 
 @dataclass(frozen=True)
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_processed_expiry.py F     [100%]
voc-datalake/lambda/shared/test/test_migration_processed_expiry.py:95: in test_a_copy_is_due_at_its_sources_own_expiry_as_s3_rounds_it
E   AssertionError: assert datetime.datetime(2026, 11, 30, 0, 0, tzinfo=datetime.timezone.utc) == datetime.datetime(2026, 12, 1, 0, 0, tzinfo=datetime.timezone.utc)
E    +  where datetime.datetime(2026, 11, 30, 0, 0, tzinfo=datetime.timezone.utc) = <function due_at at 0xe5c4b65968d0>('2026-09-01T10:30:00+00:00')
E    +    where <function due_at at 0xe5c4b65968d0> = <module 'migration_processed_expiry' from 'voc-datalake/scripts/workspaces/migration_processed_expiry.py'>.due_at
E    +  and   datetime.datetime(2026, 12, 1, 0, 0, tzinfo=datetime.timezone.utc) = <built-in method fromisoformat of type object at 0xad24be2d2cb8>('2026-12-01T00:00:00+00:00')
E    +    where <built-in method fromisoformat of type object at 0xad24be2d2cb8> = datetime.fromisoformat
FAILED voc-datalake/lambda/shared/test/test_migration_processed_expiry.py::test_a_copy_is_due_at_its_sources_own_expiry_as_s3_rounds_it[2026-09-01T10:30:00+00:00-2026-12-01T00:00:00+00:00]
========================= 1 failed, 1 warning in 0.68s =========================
```

## Green

After `migration_processed_expiry.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_processed_expiry.py .     [100%]
========================= 1 passed, 1 warning in 0.63s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_processed_expiry.py .     [100%]
========================= 1 passed, 1 warning in 0.64s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_processed_expiry.py .     [100%]
========================= 1 passed, 1 warning in 0.63s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **tests_item**: a source dated 2026-09-01 10:30 UTC falls due at 2026-12-01 00:00 UTC.
- **real_path**: option C part 2's own logic (`scripts/workspaces/migration_processed_expiry.py`, loaded as its runner expire_processed.py loads it) on moto's versioned import bucket.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree ef03e128 at 07e3d7e4e (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Replayed** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.478.00, for its own evaluator, a pick of the carry's seeded audit: the support-change record carried this entry, and its own Break, applied to the files as they are now, is red again at the test's own assertion; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at dd2bfd2a0, tree 25d6973d): train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
