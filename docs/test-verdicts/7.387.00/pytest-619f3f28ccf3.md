---
item: 7.387.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_objects.py::test_each_current_object_is_copied_at_the_same_key_below_default_as_it_was
digest: 4d1ff3284ea0b58918b1d2c9b63d5900cabb2b53a8fbe71a6015fb28f06468cb
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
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
__ test_each_current_object_is_copied_at_the_same_key_below_default_as_it_was __
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_objects.py:135: in test_each_current_object_is_copied_at_the_same_key_below_default_as_it_was
    assert copy.get(header) == source.get(header), header
E   AssertionError: CacheControl
E   assert None == 'no-cache'
E    +  where None = <built-in method get of dict object at 0xf7a8ddad3b40>('CacheControl')
E    +    where <built-in method get of dict object at 0xf7a8ddad3b40> = {'ResponseMetadata': {'RequestId': 'M0UuKnv6njuIjmLJ9xbg48JsGeK2PTrK9vJ92UzvhSC4NmTGVVRs', 'HTTPStatusCode': 200, 'HTT...ceptRanges': 'bytes', 'LastModified': datetime.datetime(2026, 12, 16, 12, 0, tzinfo=tzutc()), 'ContentLength': 24, ...}.get
E    +  and   'no-cache' = <built-in method get of dict object at 0xf7a8d7a1b400>('CacheControl')
E    +    where <built-in method get of dict object at 0xf7a8d7a1b400> = {'ResponseMetadata': {'RequestId': '2pd9Lhlgx0f27kEP11jTgL8QAvqom5iFcetncAm3hhO1C5qgX5YX', 'HTTPStatusCode': 200, 'HTT...ceptRanges': 'bytes', 'LastModified': datetime.datetime(2026, 12, 16, 12, 0, tzinfo=tzutc()), 'ContentLength': 24, ...}.get
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_objects.py::test_each_current_object_is_copied_at_the_same_key_below_default_as_it_was
============================== 1 failed in 1.02s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_objects.py::test_each_current_object_is_copied_at_the_same_key_below_default_as_it_was
============================== 1 passed in 1.03s ===============================
```

```
============================== 1 passed in 1.21s ===============================
```

```
============================== 1 passed in 1.40s ===============================
```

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
- **Judged again** by voc-eval2/1 on tree 25d6973d at dd2bfd2a0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's split of train 62's records (12-15 22:32), which gave voc-eval2 the entries train 62 alone moved.
