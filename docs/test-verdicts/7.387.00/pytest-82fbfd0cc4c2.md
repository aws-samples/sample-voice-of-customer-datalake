---
item: 7.387.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_objects.py::test_a_hold_lost_mid_page_stops_it_before_another_put_and_its_checkpoint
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_objects.py::test_a_hold_lost_mid_page_stops_it_before_another_put_and_its_checkpoint
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 14's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 98abe1c11.

## Break

A single put is written without checking the hold is still the step's.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_objects.py b/voc-datalake/scripts/workspaces/migration_objects.py
--- a/voc-datalake/scripts/workspaces/migration_objects.py
+++ b/voc-datalake/scripts/workspaces/migration_objects.py
@@ -474,7 +474,7 @@
         if data is None:
             data = _whole(body.read(), size, family)
         digest.update(data)
-        renew()  # the hold still the caller's, right before the write
+        pass  # the hold still the caller's, right before the write
         s3.put_object(Bucket=bucket, Key=target, Body=data, ChecksumAlgorithm='SHA256',
                       ChecksumSHA256=_b64_sha256(data), **condition, **arguments)
     else:
```

## Red

```
___ test_a_hold_lost_mid_page_stops_it_before_another_put_and_its_checkpoint ___
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_objects.py:366: in test_a_hold_lost_mid_page_stops_it_before_another_put_and_its_checkpoint
    assert len(_keys(deployment.s3, f'ws/{deployment.ws}/')) == 1
E   assert 3 == 1
E    +  where 3 = len({'ws/ws_01M9ZBJH82STJ3ASZHFJEKRBZ9/raw/csv_upload/2026/01/01/upload.csv': [{'ETag': '"dcb021e2d1b0d943bce6ca613c2d7285...lass': 'STANDARD', 'Key': 'ws/ws_01M9ZBJH82STJ3ASZHFJEKRBZ9/silver/web/f1/20260101T000000000000Z-0a0b0c0d.json', ...}]})
E    +    where {'ws/ws_01M9ZBJH82STJ3ASZHFJEKRBZ9/raw/csv_upload/2026/01/01/upload.csv': [{'ETag': '"dcb021e2d1b0d943bce6ca613c2d7285...lass': 'STANDARD', 'Key': 'ws/ws_01M9ZBJH82STJ3ASZHFJEKRBZ9/silver/web/f1/20260101T000000000000Z-0a0b0c0d.json', ...}]} = _keys(<botocore.client.S3 object at 0xe762f8343b60>, 'ws/ws_01M9ZBJH82STJ3ASZHFJEKRBZ9/')
E    +      where <botocore.client.S3 object at 0xe762f8343b60> = namespace(store=Store(default_holder=<function store_for.<locals>.<lambda> at 0xe762fa7ea400>, meta=<function store_fo...rding object at 0xe762f7ef8d70>, kms_key='arn:aws:kms:us-east-1:123456789012:key/9e83cba6-dc59-482c-82c6-42790093daca').s3
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_objects.py::test_a_hold_lost_mid_page_stops_it_before_another_put_and_its_checkpoint
============================== 1 failed in 1.21s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_objects.py::test_a_hold_lost_mid_page_stops_it_before_another_put_and_its_checkpoint
============================== 1 passed in 1.16s ===============================
```

```
============================== 1 passed in 1.24s ===============================
```

```
============================== 1 passed in 1.24s ===============================
```

## Reasons

- **Tests the item.** A hold lost mid page stops it before another put and its checkpoint.
- **Real path.** The real operator step (`scripts/workspaces/migrate_copy.py objects` and its engine `migration_objects.py`), loaded by path and run against moto's DynamoDB, KMS and S3; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys, counts and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (a single put is written without checking the hold is still the step's), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/243 on voc-lead's train 14 as 7.387.00 (at 98abe1c11, tree 4e627c84), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 18 (at a2c912d05) as 7.387.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.387.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.387.00: a later carry rewrote the lines the earlier verdict's break edited, so the Break is that same bug refitted to the code as it is now. The Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.387.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree 25d6973d at dd2bfd2a0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's split of train 62's records (12-15 22:32), which gave voc-eval2 the entries train 62 alone moved.
