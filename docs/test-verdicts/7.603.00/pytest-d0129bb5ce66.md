---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_objects_gone.py::test_a_store_naming_no_raw_or_import_bucket_refuses_by_name[raw_bucket_name]
digest: 45f3377a8b87f7cafcc01ceec271acbb923cc7c14ef7c48665ef9e3b955e77a0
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migration_objects_gone.py::test_a_store_naming_no_raw_or_import_bucket_refuses_by_name[raw_bucket_name]'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

When a store names no raw (or import) bucket, walk_bucket answers None, so its walks are skipped as an undeployed bucket instead of refused objects_bucket_missing. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -4270,2 +4270,2 @@
-        if not name:   # a store built without its reader: never read as nothing to judge
-            raise m1.SetupError(f'no {walk.bucket} bucket named')
+        if not name:  # voc-eval2 break
+            return None  # voc-eval2 break: a store naming no raw or import bucket read as no such bucket, its walks skipped
```

## Red

```
_ test_a_store_naming_no_raw_or_import_bucket_refuses_by_name[raw_bucket_name] _
<scratch>/voc-datalake/lambda/shared/test/test_migration_objects_gone.py:326: in test_a_store_naming_no_raw_or_import_bucket_refuses_by_name
    assert _gone(script, world).get('reason') == 'objects_bucket_missing'
E   AssertionError: assert None == 'objects_bucket_missing'
E    +  where None = <built-in method get of dict object at 0xf0bae278c300>('reason')
E    +    where <built-in method get of dict object at 0xf0bae278c300> = {'status': 'ready', 'step': 'delta-gone', 'applied': True, 'checked_at': '2026-12-15T12:00:01.476966+00:00', ...}.get
E    +      where {'status': 'ready', 'step': 'delta-gone', 'applied': True, 'checked_at': '2026-12-15T12:00:01.476966+00:00', ...} = _gone(<module 'migrate_copy' from '<scratch>/voc-datalake/scripts/workspaces/migrate_copy.py'>, namespace(ws='ws_01M9WS5TMX9R9AWMR7B16V3VDP', s3=<botocore.client.S3 object at 0xf0bae3485be0>, store=Store(default_ho...'voc-watermarks')}, workspaces=dynamodb.Table(name='voc-workspaces'), aggregates=dynamodb.Table(name='voc-aggregates')))
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_objects_gone.py::test_a_store_naming_no_raw_or_import_bucket_refuses_by_name[raw_bucket_name]
============================== 1 failed in 1.67s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_objects_gone.py::test_a_store_naming_no_raw_or_import_bucket_refuses_by_name[raw_bucket_name]
============================== 1 passed in 1.31s ===============================
```

```
============================== 1 passed in 1.27s ===============================
```

```
============================== 1 passed in 1.37s ===============================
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
