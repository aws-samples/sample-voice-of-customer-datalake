---
item: 7.387.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_objects.py::test_each_current_object_is_copied_at_the_same_key_below_default_as_it_was
digest: ed46190dfa991a03bebd9db6f42ca627da66afff9960ba4088b8c83e7da38cc3
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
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

Slice 3h-M2g2 of the migration into default: the object copy (docs/multi-workspace.md, "What moves: the S3 prefixes").

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_objects.py::test_each_current_object_is_copied_at_the_same_key_below_default_as_it_was
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 14's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 98abe1c11.

## Break

A copy no longer keeps its source's cache control.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_objects.py b/voc-datalake/scripts/workspaces/migration_objects.py
--- a/voc-datalake/scripts/workspaces/migration_objects.py
+++ b/voc-datalake/scripts/workspaces/migration_objects.py
@@ -84,7 +84,7 @@
 #: A multipart part (S3's minimum is 5 MiB): an object past ``MAX_PARTS`` of them gets larger parts (``part_size``).
 PART_SIZE: Final = 16 * 1024 * 1024
 #: The response headers a copy keeps, as GetObject names them; PutObject and CreateMultipartUpload take the same.
-KEPT_HEADERS: Final = ('ContentType', 'CacheControl', 'ContentEncoding', 'ContentDisposition', 'ContentLanguage')
+KEPT_HEADERS: Final = ('ContentType', 'ContentEncoding', 'ContentDisposition', 'ContentLanguage')
 #: The encryption a copy keeps: the same server-side encryption, under the same key.
 KEPT_ENCRYPTION: Final = ('ServerSideEncryption', 'SSEKMSKeyId', 'BucketKeyEnabled')
 
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_objects.py F           [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_objects.py:135: in test_each_current_object_is_copied_at_the_same_key_below_default_as_it_was
E   AssertionError: CacheControl
E   assert None == 'no-cache'
E    +  where None = <built-in method get of dict object at 0xf24caf051a00>('CacheControl')
E    +    where <built-in method get of dict object at 0xf24caf051a00> = {'ResponseMetadata': {'RequestId': 'n4rybW9xykEykgtmbUCPZm0IOElZgqCNKOk2csD9lgAbg41fWm0V', 'HTTPStatusCode': 200, 'HTT...ceptRanges': 'bytes', 'LastModified': datetime.datetime(2026, 12, 11, 12, 0, tzinfo=tzutc()), 'ContentLength': 24, ...}.get
E    +  and   'no-cache' = <built-in method get of dict object at 0xf24cb44e91c0>('CacheControl')
E    +    where <built-in method get of dict object at 0xf24cb44e91c0> = {'ResponseMetadata': {'RequestId': 'dpZYfoe43Gaq50WR4TWfUHuDARQauzUwUnvhimrITXMyCrCTP3lT', 'HTTPStatusCode': 200, 'HTT...ceptRanges': 'bytes', 'LastModified': datetime.datetime(2026, 12, 11, 12, 0, tzinfo=tzutc()), 'ContentLength': 24, ...}.get
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_objects.py::test_each_current_object_is_copied_at_the_same_key_below_default_as_it_was
========================= 1 failed, 1 warning in 1.03s =========================
```

## Green

After `migration_objects.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_objects.py .           [100%]
========================= 1 passed, 1 warning in 0.93s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_objects.py .           [100%]
========================= 1 passed, 1 warning in 0.96s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_objects.py .           [100%]
========================= 1 passed, 1 warning in 0.96s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Each current object is copied at the same key below default as it was.
- **Real path.** The real operator step (`scripts/workspaces/migrate_copy.py objects` and its engine `migration_objects.py`), loaded by path and run against moto's DynamoDB, KMS and S3; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys, counts and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (a copy no longer keeps its source's cache control), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/243 on voc-lead's train 14 as 7.387.00 (at 98abe1c11, tree 4e627c84), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 18 (at a2c912d05) as 7.387.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.387.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.387.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.387.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
