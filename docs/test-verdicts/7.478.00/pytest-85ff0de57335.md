---
item: 7.478.00
test: voc-datalake/lambda/shared/test/test_expire_processed.py::test_the_wired_store_expires_a_due_copy_in_moto_and_keeps_its_record
digest: 734b0790de37dc05c64982aef4cdaaf28a46aac466097110b1b8bf0f8c15474e
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-h
sha: 07e3d7e4e
tree: ef03e12803a51cfe802353fe7f9d32888735fc65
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_expire_processed.py::test_the_wired_store_expires_a_due_copy_in_moto_and_keeps_its_record
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's staged train 31 tree (25b4f4f77: 698db5706 with its landing fixes), nothing else unstaged. `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

The wired store's delete reaches no S3 delete. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/expire_processed.py
+++ b/voc-datalake/scripts/workspaces/expire_processed.py
@@ -431,1 +431,1 @@
-        delete=lambda ws, copy, record: expiry.expire(s3, bucket, ws, copy, record),
+        delete=lambda _ws, _copy, _record: expiry.CHANGED,
```

## Red

```
_____ test_the_wired_store_expires_a_due_copy_in_moto_and_keeps_its_record _____
<scratch>/voc-datalake/lambda/shared/test/test_expire_processed.py:570: in test_the_wired_store_expires_a_due_copy_in_moto_and_keeps_its_record
    assert (report['status'], report['processed']['expired'], report['processed']['waiting']) == (
E   AssertionError: assert ('ready', 0, 1) == ('ready', 1, 1)
E     
E     At index 1 diff: 0 != 1
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_expire_processed.py::test_the_wired_store_expires_a_due_copy_in_moto_and_keeps_its_record
============================== 1 failed in 1.29s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_expire_processed.py::test_the_wired_store_expires_a_due_copy_in_moto_and_keeps_its_record
============================== 1 passed in 1.30s ===============================
```

```
============================== 1 passed in 0.92s ===============================
```

```
============================== 1 passed in 0.92s ===============================
```

## Reasons

- **tests_item**: on moto the due copy goes under a delete marker, the waiting one stays, the record is `deleted` with who and why and no operator, the run is recorded and the lock released.
- **real_path**: the command's own `store_for` wiring on moto (the import bucket, voc-workspaces, voc-aggregates, KMS), through `expire_processed_step`.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree ef03e128 at 07e3d7e4e (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
