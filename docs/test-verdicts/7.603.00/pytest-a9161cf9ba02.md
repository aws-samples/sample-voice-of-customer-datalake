---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_readback.py::test_a_tag_changed_on_a_copy_refuses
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_readback.py::test_a_tag_changed_on_a_copy_refuses
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

The read-back still reads a copy's tags but digests its headers as if it had none, so a tag changed on a copy reads back as recorded (the world's copies carry no tags, so unchanged copies still match). In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_objects.py
+++ b/voc-datalake/scripts/workspaces/migration_objects.py
@@ -712,1 +712,1 @@
-    return ReadBack(digest.hexdigest(), headers_digest(headers, tags), dict(headers['Metadata']))
+    return ReadBack(digest.hexdigest(), headers_digest(headers, {}), dict(headers['Metadata']))  # voc-eval2 break: the tags read but left out of the digest
```

## Red

```
_____________________ test_a_tag_changed_on_a_copy_refuses _____________________
<scratch>/voc-datalake/lambda/shared/test/test_migration_readback.py:84: in test_a_tag_changed_on_a_copy_refuses
    assert _verify(readback, world).get('differences') == [
E   AssertionError: assert None == [{'table': 'raw-bucket', 'family': 'memory-imports', 'missing': 1, 'extra': 1}]
E    +  where None = <built-in method get of dict object at 0xeaa4f30c1880>('differences')
E    +    where <built-in method get of dict object at 0xeaa4f30c1880> = {'status': 'ready', 'summary': {'objects_verified': 5, 'walks_verified': 4}}.get
E    +      where {'status': 'ready', 'summary': {'objects_verified': 5, 'walks_verified': 4}} = _verify(<module 'migration_readback' from '<scratch>/voc-datalake/scripts/workspaces/migration_readback.py'>, namespace(ws='ws_01M9WS5T6ABTC2VY7JSR4WK66W', s3=<botocore.client.S3 object at 0xeaa4f355b770>, store=Store(default_ho...'voc-watermarks')}, workspaces=dynamodb.Table(name='voc-workspaces'), aggregates=dynamodb.Table(name='voc-aggregates')))
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_readback.py::test_a_tag_changed_on_a_copy_refuses
============================== 1 failed in 1.15s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_readback.py::test_a_tag_changed_on_a_copy_refuses
============================== 1 passed in 1.15s ===============================
```

```
============================== 1 passed in 1.13s ===============================
```

```
============================== 1 passed in 1.11s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (the read-back still reads a copy's tags but digests its headers as if it had none, so a tag changed on a copy reads back as recorded (the world's copies carry no tags, so unchanged copies still match).).
- **real_path**: it drives the product's own code (migration_objects.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: line 84: assert _verify(readback, world).get('differences') == [{'table': 'raw-bucket', 'family': 'memory-imports', 'missing': 1, 'extra': 1}] fails (the answer is ready, .get gives None).
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
