---
item: 7.387.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_objects.py::test_each_put_carries_the_bytes_sha256_for_s3_to_check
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_objects.py::test_each_put_carries_the_bytes_sha256_for_s3_to_check
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 14's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 98abe1c11.

## Break

A put's SHA-256 is taken over its bytes but the last.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_objects.py b/voc-datalake/scripts/workspaces/migration_objects.py
--- a/voc-datalake/scripts/workspaces/migration_objects.py
+++ b/voc-datalake/scripts/workspaces/migration_objects.py
@@ -247,7 +247,7 @@
                 digest.update(data)
                 renew()  # the hold still the caller's, right before the write
                 s3.put_object(Bucket=bucket, Key=target, Body=data, IfNoneMatch='*', ChecksumAlgorithm='SHA256',
-                              ChecksumSHA256=_b64_sha256(data), **_put_arguments(headers, tags))
+                              ChecksumSHA256=_b64_sha256(data[:-1]), **_put_arguments(headers, tags))
             else:
                 _multipart(s3, bucket, target, _chunks(body, part_size(size)), digest, _put_arguments(headers, tags),
                            renew)
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_objects.py F           [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_objects.py:430: in test_each_put_carries_the_bytes_sha256_for_s3_to_check
E   AssertionError: assert ('SHA256', 'i...IiAMOuHvr7E=') == ('SHA256', '/...NHt0uWwIl58=')
E     
E     At index 1 diff: 'iVPZO/HDEsjdC0R7tYTGPbnex3k8GNUXIiAMOuHvr7E=' != '/pBORdxhIUHHnln/o7V606PkVgCatkFKNHt0uWwIl58='
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_objects.py::test_each_put_carries_the_bytes_sha256_for_s3_to_check
========================= 1 failed, 1 warning in 0.89s =========================
```

## Green

After `migration_objects.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_objects.py .           [100%]
========================= 1 passed, 1 warning in 0.88s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_objects.py .           [100%]
========================= 1 passed, 1 warning in 0.89s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_objects.py .           [100%]
========================= 1 passed, 1 warning in 0.87s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Each put carries the bytes sha256 for s3 to check.
- **Real path.** The real operator step (`scripts/workspaces/migrate_copy.py objects` and its engine `migration_objects.py`), loaded by path and run against moto's DynamoDB, KMS and S3; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys, counts and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (a put's SHA-256 is taken over its bytes but the last), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/243 on voc-lead's train 14 as 7.387.00 (at 98abe1c11, tree 4e627c84), the first record of this test at its landing number: the Break, Red and Green above are this run's.
