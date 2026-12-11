---
item: 7.478.00
test: voc-datalake/lambda/shared/test/test_migration_processed_expiry.py::test_a_delete_that_raises_leaves_its_record_pending[after-s3]
digest: 8140ce2d51803780183ec9e4badac54e513525b94c31185530c4917b3904f351
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-h
sha: 688a5a0a4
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migration_processed_expiry.py::test_a_delete_that_raises_leaves_its_record_pending[after-s3]'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's staged train 31 tree (25b4f4f77: 698db5706 with its landing fixes), nothing else unstaged. `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

(Refitted at train 32 by voc-eval2, the same rule's break on today's code: 7.485.01 names the delete's marker on its line.)

The record is written `pending` only after the delete answers. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_processed_expiry.py
+++ b/voc-datalake/scripts/workspaces/migration_processed_expiry.py
@@ -143,2 +143,2 @@
-    record(copy, PENDING)  # left pending if the delete raises: it may have gone through (the runner settles it)
-    marked = replace(copy, marker=str(s3.delete_object(Bucket=bucket, Key=copy.key).get('VersionId') or ''))
+    marked = replace(copy, marker=str(s3.delete_object(Bucket=bucket, Key=copy.key).get('VersionId') or ''))
+    record(copy, PENDING)
```

## Red

```
________ test_a_delete_that_raises_leaves_its_record_pending[after-s3] _________
<scratch>/voc-datalake/lambda/shared/test/test_migration_processed_expiry.py:252: in test_a_delete_that_raises_leaves_its_record_pending
    assert (records, _current(s3, key)) == (['pending'], None if after else b'x')
E   AssertionError: assert ([], None) == (['pending'], None)
E     
E     At index 0 diff: [] != ['pending']
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_processed_expiry.py::test_a_delete_that_raises_leaves_its_record_pending[after-s3]
============================== 1 failed in 0.64s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_processed_expiry.py::test_a_delete_that_raises_leaves_its_record_pending[after-s3]
============================== 1 passed in 0.61s ===============================
```

```
============================== 1 passed in 0.60s ===============================
```

```
============================== 1 passed in 0.61s ===============================
```

## Reasons

- **tests_item**: a delete that raises after S3 wrote the marker leaves its record `pending`.
- **real_path**: option C part 2's own logic (`scripts/workspaces/migration_processed_expiry.py`, loaded as its runner expire_processed.py loads it) on moto's versioned import bucket.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
