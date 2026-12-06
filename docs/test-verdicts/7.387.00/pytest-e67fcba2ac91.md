---
item: 7.387.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_objects.py::test_the_encryptions_bucket_key_setting_is_kept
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_objects.py::test_the_encryptions_bucket_key_setting_is_kept
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 14's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 98abe1c11.

## Break

A copy no longer keeps its source's bucket key setting.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_objects.py b/voc-datalake/scripts/workspaces/migration_objects.py
--- a/voc-datalake/scripts/workspaces/migration_objects.py
+++ b/voc-datalake/scripts/workspaces/migration_objects.py
@@ -70,7 +70,7 @@
 #: The response headers a copy keeps, as GetObject names them; PutObject and CreateMultipartUpload take the same.
 KEPT_HEADERS: Final = ('ContentType', 'CacheControl', 'ContentEncoding', 'ContentDisposition', 'ContentLanguage')
 #: The encryption a copy keeps: the same server-side encryption, under the same key.
-KEPT_ENCRYPTION: Final = ('ServerSideEncryption', 'SSEKMSKeyId', 'BucketKeyEnabled')
+KEPT_ENCRYPTION: Final = ('ServerSideEncryption', 'SSEKMSKeyId')
 
 
 class ObjectDiffers(Exception):
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_objects.py F           [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_objects.py:509: in test_the_encryptions_bucket_key_setting_is_kept
E   AssertionError: assert None == True
E    +  where None = <built-in method get of dict object at 0xf223e92a3c40>('BucketKeyEnabled')
E    +    where <built-in method get of dict object at 0xf223e92a3c40> = {'ResponseMetadata': {'RequestId': 'clgFgmdF7o1YR6E7dnhUBL6TLJ35YInxLFPIprAs0MDIsOcOf4kC', 'HTTPStatusCode': 200, 'HTT...AcceptRanges': 'bytes', 'LastModified': datetime.datetime(2026, 12, 6, 12, 0, tzinfo=tzutc()), 'ContentLength': 2, ...}.get
E    +  and   True = <built-in method get of dict object at 0xf223e92b1a40>('BucketKeyEnabled')
E    +    where <built-in method get of dict object at 0xf223e92b1a40> = {'ResponseMetadata': {'RequestId': 'coPRQ2ElloyCsbWXCTLviL6qjyHq5qRgHMedB6qHJRt0QbaxL1ZC', 'HTTPStatusCode': 200, 'HTT...AcceptRanges': 'bytes', 'LastModified': datetime.datetime(2026, 12, 6, 12, 0, tzinfo=tzutc()), 'ContentLength': 2, ...}.get
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_objects.py::test_the_encryptions_bucket_key_setting_is_kept
========================= 1 failed, 1 warning in 0.89s =========================
```

## Green

After `migration_objects.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_objects.py .           [100%]
========================= 1 passed, 1 warning in 0.91s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_objects.py .           [100%]
========================= 1 passed, 1 warning in 0.82s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_objects.py .           [100%]
========================= 1 passed, 1 warning in 0.86s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The encryptions bucket key setting is kept.
- **Real path.** The real operator step (`scripts/workspaces/migrate_copy.py objects` and its engine `migration_objects.py`), loaded by path and run against moto's DynamoDB, KMS and S3; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys, counts and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (a copy no longer keeps its source's bucket key setting), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/243 on voc-lead's train 14 as 7.387.00 (at 98abe1c11, tree 4e627c84), the first record of this test at its landing number: the Break, Red and Green above are this run's.
