---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_readback.py::test_a_copy_gone_before_its_read_is_none_and_counts_missing
digest: f1084f7486dabbaa98e0371af37809c73bafe3e566d60b6b83b6554b17b1e6cb
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/3g3c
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

M3's code (train 62, the owner's yes of 12-14 20:25; voc-lead's 20:26): the pieces run --apply --hold and resume --apply need before their refusal is lifted.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_readback.py::test_a_copy_gone_before_its_read_is_none_and_counts_missing
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

A copy gone at its GET (a 404) reads back as an empty object instead of None, so it is held as a copy instead of counting missing. (Refitted on the carried tree: read_back_copy now names the 404 codes in a local `gone` tuple and also reads the tags (a second 404 return); the pre-judge broke the same rule before the line moved.) In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_objects.py
+++ b/voc-datalake/scripts/workspaces/migration_objects.py
@@ -694,4 +694,4 @@
-        there = s3.get_object(Bucket=bucket, Key=key)
-    except Exception as error:
-        if _error_code(error) in gone:
-            return None
+        there = s3.get_object(Bucket=bucket, Key=key)
+    except Exception as error:
+        if _error_code(error) in gone:
+            return ReadBack('', '', {})  # voc-eval2 break
```

## Red

```
_________ test_a_copy_gone_before_its_read_is_none_and_counts_missing __________
<scratch>/voc-datalake/lambda/shared/test/test_migration_readback.py:174: in test_a_copy_gone_before_its_read_is_none_and_counts_missing
    assert readback.objects.read_back_copy(world.s3, prefixes.RAW, _copy(world, 'raw/never/there.json')) is None
E   AssertionError: assert ReadBack(sha256='', headers_sha256='', metadata={}) is None
E    +  where ReadBack(sha256='', headers_sha256='', metadata={}) = <function read_back_copy at 0xe903492f6770>(<botocore.client.S3 object at 0xe90343a67770>, 'raw-bucket-s3p', 'ws/ws_01M9WS5T7CAMRXG9NT0HVGRRDW/raw/never/there.json')
E    +    where <function read_back_copy at 0xe903492f6770> = <module 'migration_objects' from '<scratch>/voc-datalake/scripts/workspaces/migration_objects.py'>.read_back_copy
E    +      where <module 'migration_objects' from '<scratch>/voc-datalake/scripts/workspaces/migration_objects.py'> = <module 'migration_readback' from '<scratch>/voc-datalake/scripts/workspaces/migration_readback.py'>.objects
E    +    and   <botocore.client.S3 object at 0xe90343a67770> = namespace(ws='ws_01M9WS5T7CAMRXG9NT0HVGRRDW', s3=<botocore.client.S3 object at 0xe90343a67770>, store=Store(default_ho...'voc-watermarks')}, workspaces=dynamodb.Table(name='voc-workspaces'), aggregates=dynamodb.Table(name='voc-aggregates')).s3
E    +    and   'raw-bucket-s3p' = prefixes.RAW
E    +    and   'ws/ws_01M9WS5T7CAMRXG9NT0HVGRRDW/raw/never/there.json' = _copy(namespace(ws='ws_01M9WS5T7CAMRXG9NT0HVGRRDW', s3=<botocore.client.S3 object at 0xe90343a67770>, store=Store(default_ho...'voc-watermarks')}, workspaces=dynamodb.Table(name='voc-workspaces'), aggregates=dynamodb.Table(name='voc-aggregates')), 'raw/never/there.json')
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_readback.py::test_a_copy_gone_before_its_read_is_none_and_counts_missing
============================== 1 failed in 1.13s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_readback.py::test_a_copy_gone_before_its_read_is_none_and_counts_missing
============================== 1 passed in 1.33s ===============================
```

```
============================== 1 passed in 1.14s ===============================
```

```
============================== 1 passed in 1.36s ===============================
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
