---
item: 7.387.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_objects.py::test_a_hold_lost_before_the_completion_aborts_the_upload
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_objects.py::test_a_hold_lost_before_the_completion_aborts_the_upload
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 14's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 98abe1c11.

## Break

A multipart upload is completed without checking the hold is still the step's.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_objects.py b/voc-datalake/scripts/workspaces/migration_objects.py
--- a/voc-datalake/scripts/workspaces/migration_objects.py
+++ b/voc-datalake/scripts/workspaces/migration_objects.py
@@ -364,7 +364,7 @@
             answer = s3.upload_part(Bucket=bucket, Key=key, UploadId=upload, PartNumber=number, Body=chunk,
                                     ChecksumAlgorithm='SHA256', ChecksumSHA256=checksum)
             parts.append({'ETag': answer['ETag'], 'PartNumber': number, 'ChecksumSHA256': checksum})
-        renew()  # right before the completion, the write that makes the copy
+        pass  # right before the completion, the write that makes the copy
         s3.complete_multipart_upload(Bucket=bucket, Key=key, UploadId=upload, IfNoneMatch='*',
                                      MultipartUpload={'Parts': parts})
     except BaseException:
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_objects.py F           [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_objects.py:409: in test_a_hold_lost_before_the_completion_aborts_the_upload
voc-datalake/lambda/shared/test/test_migrate_copy_objects.py:396: in _multipart_with_the_hold_lost
E   AssertionError: assert [{'Bucket': '...h': '*', ...}] == []
E     
E     Left contains one more item: {'Bucket': 'raw-bucket', 'Key': 'ws/ws_01M95KKB464GV71B8AY3HAVW93/raw/aaa/big.jsonl', 'UploadId': 'Byavpo3MO5jHvwqjdMbMDcdJBWqafBOvD9L4uffMU2CbXdGRDcp4wktAGw', 'IfNoneMatch': '*', ...}
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_objects.py::test_a_hold_lost_before_the_completion_aborts_the_upload
========================= 1 failed, 1 warning in 0.98s =========================
```

## Green

After `migration_objects.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_objects.py .           [100%]
========================= 1 passed, 1 warning in 0.86s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_objects.py .           [100%]
========================= 1 passed, 1 warning in 0.82s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_objects.py .           [100%]
========================= 1 passed, 1 warning in 0.88s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A hold lost before the completion aborts the upload.
- **Real path.** The real operator step (`scripts/workspaces/migrate_copy.py objects` and its engine `migration_objects.py`), loaded by path and run against moto's DynamoDB, KMS and S3; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys, counts and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (a multipart upload is completed without checking the hold is still the step's), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/243 on voc-lead's train 14 as 7.387.00 (at 98abe1c11, tree 4e627c84), the first record of this test at its landing number: the Break, Red and Green above are this run's.
