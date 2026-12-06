---
item: 7.386.00
test: voc-datalake/lambda/jobs/retention/test/test_migration_object_copies.py::test_holds_key_is_the_exact_key_with_data
digest: 78458b4af62c7dd6c808e69650fdcab08fd608b3bde640c125f9dcba8c3a808c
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

Slice 3h-M2g1 of the migration into default: the erasure's reach to default's object copies, built before the copy that makes them (docs/multi-workspace.md, M2).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_migration_object_copies.py::test_holds_key_is_the_exact_key_with_data
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 14's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 98abe1c11.

## Break

A longer key the key prefixes counts as the key itself.

```diff
diff --git a/voc-datalake/lambda/shared/retention.py b/voc-datalake/lambda/shared/retention.py
--- a/voc-datalake/lambda/shared/retention.py
+++ b/voc-datalake/lambda/shared/retention.py
@@ -795,7 +795,7 @@
     key order, ``key`` itself first among the keys it prefixes, so it stops at the first page naming another key."""
     paginator = s3.get_paginator('list_object_versions')
     for page in paginator.paginate(Bucket=bucket, Prefix=key):
-        if any(entry.get('Key') == key and entry.get('VersionId') for entry in page.get('Versions', [])):
+        if any(str(entry.get('Key', '')).startswith(key) and entry.get('VersionId') for entry in page.get('Versions', [])):
             return True
         listed = [*page.get('Versions', []), *page.get('DeleteMarkers', [])]
         if any(entry.get('Key') != key for entry in listed):
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_migration_object_copies.py F [100%]
voc-datalake/lambda/jobs/retention/test/test_migration_object_copies.py:528: in test_holds_key_is_the_exact_key_with_data
E   AssertionError: assert not True
E    +  where True = <function holds_key at 0xeff58d9024b0>(<botocore.client.S3 object at 0xeff58be19400>, 'test-raw-data-bucket', 'raw/a.json')
E    +    where <function holds_key at 0xeff58d9024b0> = retention.holds_key
FAILED voc-datalake/lambda/jobs/retention/test/test_migration_object_copies.py::test_holds_key_is_the_exact_key_with_data
========================= 1 failed, 1 warning in 0.45s =========================
```

## Green

After `retention.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_migration_object_copies.py . [100%]
========================= 1 passed, 1 warning in 0.40s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_migration_object_copies.py . [100%]
========================= 1 passed, 1 warning in 0.40s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_migration_object_copies.py . [100%]
========================= 1 passed, 1 warning in 0.42s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Holds key is the exact key with data.
- **Real path.** The real retention worker (`lambda/jobs/retention/handler.py`, its copies and the shared retention rules) driven through its handler over moto's DynamoDB and S3; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys, counts and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (a longer key the key prefixes counts as the key itself), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/243 on voc-lead's train 14 as 7.386.00 (at 98abe1c11, tree 4e627c84), the first record of this test at its landing number: the Break, Red and Green above are this run's.
