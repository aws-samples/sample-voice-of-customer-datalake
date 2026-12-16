---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_objects_gone.py::test_a_store_naming_no_raw_or_import_bucket_refuses_by_name[raw_bucket_name]
digest: ba625108d13be0c8ed0659125b3e242ca6fdad12d6a0f89d82f354f707d0334c
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/3g3c
sha: a6d0f373d
tree: a760b4aa18a9285824a69b6e20a335b9908f3938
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migration_objects_gone.py::test_a_store_naming_no_raw_or_import_bucket_refuses_by_name[raw_bucket_name]'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

When a store names no raw (or import) bucket, walk_bucket answers None, so its walks are skipped as an undeployed bucket instead of refused objects_bucket_missing. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -4280,2 +4280,2 @@
-        if not name:   # a store built without its reader: never read as nothing to judge
-            raise m1.SetupError(f'no {walk.bucket} bucket named')
+        if not name:  # voc-eval2 break
+            return None  # voc-eval2 break: a store naming no raw or import bucket read as no such bucket, its walks skipped
```

## Red

```
_ test_a_store_naming_no_raw_or_import_bucket_refuses_by_name[raw_bucket_name] _
<scratch>/voc-datalake/lambda/shared/test/test_migration_objects_gone.py:347: in test_a_store_naming_no_raw_or_import_bucket_refuses_by_name
    assert _gone(script, world).get('reason') == 'objects_bucket_missing'
E   AssertionError: assert None == 'objects_bucket_missing'
E    +  where None = <built-in method get of dict object at 0xf02fcce0dfc0>('reason')
E    +    where <built-in method get of dict object at 0xf02fcce0dfc0> = {'status': 'ready', 'step': 'delta-gone', 'applied': True, 'checked_at': '2026-12-16T12:00:00.954280+00:00', ...}.get
E    +      where {'status': 'ready', 'step': 'delta-gone', 'applied': True, 'checked_at': '2026-12-16T12:00:00.954280+00:00', ...} = _gone(<module 'migrate_copy' from '<scratch>/voc-datalake/scripts/workspaces/migrate_copy.py'>, namespace(ws='ws_01M9ZBJH4S3448C5N11PMSFFF9', s3=<botocore.client.S3 object at 0xf02fcd2d1fd0>, store=Store(default_ho...'voc-watermarks')}, workspaces=dynamodb.Table(name='voc-workspaces'), aggregates=dynamodb.Table(name='voc-aggregates')))
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_objects_gone.py::test_a_store_naming_no_raw_or_import_bucket_refuses_by_name[raw_bucket_name]
============================== 1 failed in 1.06s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_objects_gone.py::test_a_store_naming_no_raw_or_import_bucket_refuses_by_name[raw_bucket_name]
============================== 1 passed in 0.97s ===============================
```

```
============================== 1 passed in 0.94s ===============================
```

```
============================== 1 passed in 1.00s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (when a store names no raw (or import) bucket, walk_bucket answers None, so its walks are skipped as an undeployed bucket instead of refused objects_bucket_missing.).
- **real_path**: it drives the product's own code (migrate_copy.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: line 234: assert _gone(script, world).get('reason') == 'objects_bucket_missing' fails (the step answers ready/checked, reason None).
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree a760b4aa at a6d0f373d (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
