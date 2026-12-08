---
item: 7.387.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_objects.py::test_the_encryptions_bucket_key_setting_is_kept
digest: b7632774023cd38593d020224e9e96d704a82406663c3c7284b3afc459546be1
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: 296ec03c9
tree: 61b26226a97ab64bf130423aa71082431de16b50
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
@@ -83,7 +83,7 @@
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
E    +  where None = <built-in method get of dict object at 0xf722cef93ec0>('BucketKeyEnabled')
E    +    where <built-in method get of dict object at 0xf722cef93ec0> = {'ResponseMetadata': {'RequestId': 'nOu19qJFoFK1s117piKh7zoKfLHwXrhw0U70WVC8BOc1puWZnmto', 'HTTPStatusCode': 200, 'HTT...AcceptRanges': 'bytes', 'LastModified': datetime.datetime(2026, 12, 8, 12, 0, tzinfo=tzutc()), 'ContentLength': 2, ...}.get
E    +  and   True = <built-in method get of dict object at 0xf722d3d37500>('BucketKeyEnabled')
E    +    where <built-in method get of dict object at 0xf722d3d37500> = {'ResponseMetadata': {'RequestId': '0YJqWv9gypa5EiAQOHwuegNPsWh8oaRhsfOzTJ7Vuk1MyUf4niV4', 'HTTPStatusCode': 200, 'HTT...AcceptRanges': 'bytes', 'LastModified': datetime.datetime(2026, 12, 8, 12, 0, tzinfo=tzutc()), 'ContentLength': 2, ...}.get
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_objects.py::test_the_encryptions_bucket_key_setting_is_kept
========================= 1 failed, 1 warning in 1.02s =========================
```

## Green

After `migration_objects.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_objects.py .           [100%]
========================= 1 passed, 1 warning in 1.00s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_objects.py .           [100%]
========================= 1 passed, 1 warning in 1.73s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_objects.py .           [100%]
========================= 1 passed, 1 warning in 1.09s =========================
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
- **Re-recorded** by voc-eval/248 on voc-lead's train 18 (at a2c912d05) as 7.387.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.387.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.387.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
