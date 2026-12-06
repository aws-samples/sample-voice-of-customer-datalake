---
item: 7.387.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_objects.py::test_an_abort_that_fails_hides_nothing
digest: a80f6d50fc65378f283a57886b32921dc37e1115bcf5814491c5ba522ef59daa
verdict: ACCEPT
evaluator: voc-eval/243
author: voc-mp-d/author
sha: 98abe1c11
tree: 4e627c849a6d1de034618ed492ec5762aad55473
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Slice 3h-M2g2 of the migration into default: the object copy (docs/multi-workspace.md, "What moves: the S3 prefixes").

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_objects.py::test_an_abort_that_fails_hides_nothing
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 14's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 98abe1c11.

## Break

An abort that fails raises its own error, hiding the one that stopped the upload.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_objects.py b/voc-datalake/scripts/workspaces/migration_objects.py
--- a/voc-datalake/scripts/workspaces/migration_objects.py
+++ b/voc-datalake/scripts/workspaces/migration_objects.py
@@ -368,8 +368,7 @@
         s3.complete_multipart_upload(Bucket=bucket, Key=key, UploadId=upload, IfNoneMatch='*',
                                      MultipartUpload={'Parts': parts})
     except BaseException:
-        with contextlib.suppress(Exception):
-            s3.abort_multipart_upload(Bucket=bucket, Key=key, UploadId=upload)
+        s3.abort_multipart_upload(Bucket=bucket, Key=key, UploadId=upload)
         raise
 
 
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_objects.py F           [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_objects.py:540: in test_an_abort_that_fails_hides_nothing
E   AssertionError: assert ClientError('An error occurred (NoSuchUpload) when calling the AbortMultipartUpload operation: Unknown') is ClientError('An error occurred (PreconditionFailed) when calling the CompleteMultipartUpload operation: Unknown')
E    +  where ClientError('An error occurred (NoSuchUpload) when calling the AbortMultipartUpload operation: Unknown') = <ExceptionInfo ClientError('An error occurred (NoSuchUpload) when calling the AbortMultipartUpload operation: Unknown') tblen=5>.value
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_objects.py::test_an_abort_that_fails_hides_nothing
========================= 1 failed, 1 warning in 0.47s =========================
```

## Green

After `migration_objects.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_objects.py .           [100%]
========================= 1 passed, 1 warning in 0.43s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_objects.py .           [100%]
========================= 1 passed, 1 warning in 0.43s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_objects.py .           [100%]
========================= 1 passed, 1 warning in 0.43s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** An abort that fails hides nothing.
- **Real path.** The real operator step (`scripts/workspaces/migrate_copy.py objects` and its engine `migration_objects.py`), loaded by path and run against moto's DynamoDB, KMS and S3; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys, counts and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (an abort that fails raises its own error, hiding the one that stopped the upload), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/243 on voc-lead's train 14 as 7.387.00 (at 98abe1c11, tree 4e627c84), the first record of this test at its landing number: the Break, Red and Green above are this run's.
