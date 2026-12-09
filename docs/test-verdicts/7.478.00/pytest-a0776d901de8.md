---
item: 7.478.00
test: voc-datalake/lambda/shared/test/test_migration_processed_expiry.py::test_a_copy_is_due_at_its_sources_own_expiry_as_s3_rounds_it[2026-09-01T10:30:00+00:00-2026-12-01T00:00:00+00:00]
digest: fc74a40e8e3f4bccb62b812ad01375e84c8a76d3b80faa547e0885e85855c45a
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-h
sha: 74b12a053
tree: 611e8606f444883e318452d2d23089da8d4c7cac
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

A copy falls due at the same day's midnight, not the next day's as S3 rounds. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_processed_expiry.py
+++ b/voc-datalake/scripts/workspaces/migration_processed_expiry.py
@@ -60,1 +60,1 @@
-    return at.replace(hour=0, minute=0, second=0, microsecond=0) + timedelta(days=1)
+    return at.replace(hour=0, minute=0, second=0, microsecond=0)
```

## Red

```
_ test_a_copy_is_due_at_its_sources_own_expiry_as_s3_rounds_it[2026-09-01T10:30:00+00:00-2026-12-01T00:00:00+00:00] _
<scratch>/voc-datalake/lambda/shared/test/test_migration_processed_expiry.py:89: in test_a_copy_is_due_at_its_sources_own_expiry_as_s3_rounds_it
    assert expiry.due_at(stamp) == datetime.fromisoformat(due)
E   AssertionError: assert datetime.datetime(2026, 11, 30, 0, 0, tzinfo=datetime.timezone.utc) == datetime.datetime(2026, 12, 1, 0, 0, tzinfo=datetime.timezone.utc)
E    +  where datetime.datetime(2026, 11, 30, 0, 0, tzinfo=datetime.timezone.utc) = <function due_at at 0xf54f8ef98e00>('2026-09-01T10:30:00+00:00')
E    +    where <function due_at at 0xf54f8ef98e00> = <module 'migration_processed_expiry' from '<scratch>/voc-datalake/scripts/workspaces/migration_processed_expiry.py'>.due_at
E    +  and   datetime.datetime(2026, 12, 1, 0, 0, tzinfo=datetime.timezone.utc) = <built-in method fromisoformat of type object at 0xc520a9a02cb8>('2026-12-01T00:00:00+00:00')
E    +    where <built-in method fromisoformat of type object at 0xc520a9a02cb8> = datetime.fromisoformat
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_processed_expiry.py::test_a_copy_is_due_at_its_sources_own_expiry_as_s3_rounds_it[2026-09-01T10:30:00+00:00-2026-12-01T00:00:00+00:00]
============================== 1 failed in 0.47s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_processed_expiry.py::test_a_copy_is_due_at_its_sources_own_expiry_as_s3_rounds_it[2026-09-01T10:30:00+00:00-2026-12-01T00:00:00+00:00]
============================== 1 passed in 0.44s ===============================
```

```
============================== 1 passed in 0.44s ===============================
```

```
============================== 1 passed in 0.45s ===============================
```

## Reasons

- **tests_item**: a source dated 2026-09-01 10:30 UTC falls due at 2026-12-01 00:00 UTC.
- **real_path**: option C part 2's own logic (`scripts/workspaces/migration_processed_expiry.py`, loaded as its runner expire_processed.py loads it) on moto's versioned import bucket.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree 611e8606 at 74b12a053 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
