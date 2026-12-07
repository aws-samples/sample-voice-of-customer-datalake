---
item: 7.387.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_objects.py::test_a_hold_lost_before_the_first_put_writes_nothing
digest: f3e2dc53ab31dc6e73f8ca69150fe21d6d53dc0ad5d639512464ed982bbe2fd8
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: a2c912d05
tree: 2886c3530112abc8f493d8595f39cf73cf6d4630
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_objects.py::test_a_hold_lost_before_the_first_put_writes_nothing
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 14's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 98abe1c11.

## Break

A single put is written without checking the hold is still the step's.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_objects.py b/voc-datalake/scripts/workspaces/migration_objects.py
--- a/voc-datalake/scripts/workspaces/migration_objects.py
+++ b/voc-datalake/scripts/workspaces/migration_objects.py
@@ -306,7 +306,7 @@
                 if data is None:
                     data = _whole(body.read(), size, family)
                 digest.update(data)
-                renew()  # the hold still the caller's, right before the write
+                pass  # the hold still the caller's, right before the write
                 s3.put_object(Bucket=bucket, Key=target, Body=data, IfNoneMatch='*', ChecksumAlgorithm='SHA256',
                               ChecksumSHA256=_b64_sha256(data), **_put_arguments(headers, tags))
             else:
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_objects.py F           [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_objects.py:374: in test_a_hold_lost_before_the_first_put_writes_nothing
E   assert not {'ws/ws_01M986024P8HA1QA37Z9YZKSSQ/raw/csv_upload/2026/01/01/upload.csv': [{'ETag': '"dcb021e2d1b0d943bce6ca613c2d7285...torageClass': 'STANDARD', 'Key': 'ws/ws_01M986024P8HA1QA37Z9YZKSSQ/raw/web/2026/01/01/f1/0123456789abcdef.json', ...}]}
E    +  where {'ws/ws_01M986024P8HA1QA37Z9YZKSSQ/raw/csv_upload/2026/01/01/upload.csv': [{'ETag': '"dcb021e2d1b0d943bce6ca613c2d7285...torageClass': 'STANDARD', 'Key': 'ws/ws_01M986024P8HA1QA37Z9YZKSSQ/raw/web/2026/01/01/f1/0123456789abcdef.json', ...}]} = _keys(<botocore.client.S3 object at 0xfd97fc40c440>, 'ws/ws_01M986024P8HA1QA37Z9YZKSSQ/')
E    +    where <botocore.client.S3 object at 0xfd97fc40c440> = namespace(store=Store(default_holder=<function store_for.<locals>.<lambda> at 0xfd97fc405bc0>, meta=<function store_fo...rding object at 0xfd97fc13ea50>, kms_key='arn:aws:kms:us-east-1:123456789012:key/16903fdb-efe5-4a34-81da-b2040192c857').s3
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_objects.py::test_a_hold_lost_before_the_first_put_writes_nothing
========================= 1 failed, 1 warning in 0.99s =========================
```

## Green

After `migration_objects.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_objects.py .           [100%]
========================= 1 passed, 1 warning in 0.89s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_objects.py .           [100%]
========================= 1 passed, 1 warning in 0.95s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_objects.py .           [100%]
========================= 1 passed, 1 warning in 0.90s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A hold lost before the first put writes nothing.
- **Real path.** The real operator step (`scripts/workspaces/migrate_copy.py objects` and its engine `migration_objects.py`), loaded by path and run against moto's DynamoDB, KMS and S3; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys, counts and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (a single put is written without checking the hold is still the step's), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/243 on voc-lead's train 14 as 7.387.00 (at 98abe1c11, tree 4e627c84), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 18 (at a2c912d05) as 7.387.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
