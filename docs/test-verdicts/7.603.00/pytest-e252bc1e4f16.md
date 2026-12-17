---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_readback.py::test_a_copy_gone_before_its_read_is_none_and_counts_missing
digest: fa66a68b0e69135a8280b72393e2497b918e7f282d2702a4c5a79ee7070d4ddd
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/3g3c
sha: a21d6448c
tree: e11753dcf04c1787d0ce212e5520c8bbcd665b41
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

M3's code (train 62, the owner's yes of 12-14 20:25; voc-lead's 20:26): the pieces run --apply --hold and resume --apply need before their refusal is lifted.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_readback.py::test_a_copy_gone_before_its_read_is_none_and_counts_missing
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

A copy gone at its GET (a 404) reads back as an empty object instead of None, so it is held as a copy instead of counting missing. (Refitted on the carried tree: read_back_copy now names the 404 codes in a local `gone` tuple and also reads the tags (a second 404 return); the pre-judge broke the same rule before the line moved.) In the scratch tree:.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_objects.py b/voc-datalake/scripts/workspaces/migration_objects.py
--- a/voc-datalake/scripts/workspaces/migration_objects.py
+++ b/voc-datalake/scripts/workspaces/migration_objects.py
@@ -690,7 +690,7 @@
         there = s3.get_object(Bucket=bucket, Key=key)
     except Exception as error:
         if _error_code(error) in gone:
-            return None
+            return ReadBack('', '', {})  # voc-eval2 break
         raise
     digest = _Hashed()
     try:
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_readback.py F             [100%]
voc-datalake/lambda/shared/test/test_migration_readback.py:175: in test_a_copy_gone_before_its_read_is_none_and_counts_missing
E   AssertionError: assert ReadBack(sha256='', headers_sha256='', metadata={}) is None
E    +  where ReadBack(sha256='', headers_sha256='', metadata={}) = <function read_back_copy at 0xfe46351516f0>(<botocore.client.S3 object at 0xfe46312582f0>, 'raw-bucket-s3p', 'ws/ws_01MA1XZ84MHJMQMM7VPWNDF4H2/raw/never/there.json')
E    +    where <function read_back_copy at 0xfe46351516f0> = <module 'migration_objects' from 'voc-datalake/scripts/workspaces/migration_objects.py'>.read_back_copy
E    +      where <module 'migration_objects' from 'voc-datalake/scripts/workspaces/migration_objects.py'> = <module 'migration_readback' from 'voc-datalake/scripts/workspaces/migration_readback.py'>.objects
E    +    and   <botocore.client.S3 object at 0xfe46312582f0> = namespace(ws='ws_01MA1XZ84MHJMQMM7VPWNDF4H2', s3=<botocore.client.S3 object at 0xfe46312582f0>, store=Store(default_ho...'voc-watermarks')}, workspaces=dynamodb.Table(name='voc-workspaces'), aggregates=dynamodb.Table(name='voc-aggregates')).s3
E    +    and   'raw-bucket-s3p' = prefixes.RAW
E    +    and   'ws/ws_01MA1XZ84MHJMQMM7VPWNDF4H2/raw/never/there.json' = _copy(namespace(ws='ws_01MA1XZ84MHJMQMM7VPWNDF4H2', s3=<botocore.client.S3 object at 0xfe46312582f0>, store=Store(default_ho...'voc-watermarks')}, workspaces=dynamodb.Table(name='voc-workspaces'), aggregates=dynamodb.Table(name='voc-aggregates')), 'raw/never/there.json')
FAILED voc-datalake/lambda/shared/test/test_migration_readback.py::test_a_copy_gone_before_its_read_is_none_and_counts_missing
========================= 1 failed, 1 warning in 1.09s =========================
```

## Green

After `migration_objects.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_readback.py .             [100%]
========================= 1 passed, 1 warning in 1.19s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_readback.py .             [100%]
========================= 1 passed, 1 warning in 1.13s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_readback.py .             [100%]
========================= 1 passed, 1 warning in 1.15s =========================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (a copy gone at its GET (a 404) reads back as an empty object instead of None, so it is held as a copy instead of counting missing. (Refitted on the carried tree: read_back_copy now names the 404 codes in a local `gone` tuple and also reads the tags (a second 404 return); the pre-judge broke the same rule before the line moved.)).
- **real_path**: it drives the product's own code (migration_objects.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert readback.objects.read_back_copy(...) is None fails: ReadBack(sha256='', headers_sha256='', metadata={})
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree a760b4aa at a6d0f373d (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.610.00's final carry (at a21d6448c, tree e11753dc), for its own evaluator, voc-eval2: train 7.610.00's final carry edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
