---
item: 7.387.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_objects.py::test_a_hold_lost_before_the_first_put_writes_nothing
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_objects.py::test_a_hold_lost_before_the_first_put_writes_nothing
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 14's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 98abe1c11.

## Break

A single put is written without checking the hold is still the step's.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_objects.py b/voc-datalake/scripts/workspaces/migration_objects.py
--- a/voc-datalake/scripts/workspaces/migration_objects.py
+++ b/voc-datalake/scripts/workspaces/migration_objects.py
@@ -245,7 +245,7 @@
             if size <= SINGLE_PUT_MAX:
                 data = body.read()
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
E   assert not {'ws/ws_01M95KKB1TPCQ74K9CHXH9YPF3/raw/csv_upload/2026/01/01/upload.csv': [{'ETag': '"dcb021e2d1b0d943bce6ca613c2d7285...torageClass': 'STANDARD', 'Key': 'ws/ws_01M95KKB1TPCQ74K9CHXH9YPF3/raw/web/2026/01/01/f1/0123456789abcdef.json', ...}]}
E    +  where {'ws/ws_01M95KKB1TPCQ74K9CHXH9YPF3/raw/csv_upload/2026/01/01/upload.csv': [{'ETag': '"dcb021e2d1b0d943bce6ca613c2d7285...torageClass': 'STANDARD', 'Key': 'ws/ws_01M95KKB1TPCQ74K9CHXH9YPF3/raw/web/2026/01/01/f1/0123456789abcdef.json', ...}]} = _keys(<botocore.client.S3 object at 0xff02b49a3230>, 'ws/ws_01M95KKB1TPCQ74K9CHXH9YPF3/')
E    +    where <botocore.client.S3 object at 0xff02b49a3230> = namespace(store=Store(default_holder=<function store_for.<locals>.<lambda> at 0xff02b2779d20>, meta=<function store_fo...rding object at 0xff02b1efc2f0>, kms_key='arn:aws:kms:us-east-1:123456789012:key/9fe5dd8c-bbf8-4acb-8c4b-a17da917bd35').s3
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_objects.py::test_a_hold_lost_before_the_first_put_writes_nothing
========================= 1 failed, 1 warning in 0.85s =========================
```

## Green

After `migration_objects.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_objects.py .           [100%]
========================= 1 passed, 1 warning in 0.84s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_objects.py .           [100%]
========================= 1 passed, 1 warning in 0.82s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_objects.py .           [100%]
========================= 1 passed, 1 warning in 0.77s =========================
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
