---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_readback.py::test_a_raw_copy_carrying_an_old_stamp_is_judged_as_any_other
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_readback.py::test_a_raw_copy_carrying_an_old_stamp_is_judged_as_any_other
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

The 'walk.expires and' guard is dropped, so a raw copy carrying an old stamp is judged due like a processed copy and left out instead of counted as one more. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_readback.py
+++ b/voc-datalake/scripts/workspaces/migration_readback.py
@@ -99,1 +99,1 @@
-        if walk.expires and expiry.judge(key, {'Metadata': back.metadata}, now).verdict == expiry.DUE:
+        if expiry.judge(key, {'Metadata': back.metadata}, now).verdict == expiry.DUE:  # voc-eval2 break: any walk's stamped copy judged by the expiry rule
```

## Red

```
_________ test_a_raw_copy_carrying_an_old_stamp_is_judged_as_any_other _________
<scratch>/voc-datalake/lambda/shared/test/test_migration_readback.py:221: in test_a_raw_copy_carrying_an_old_stamp_is_judged_as_any_other
    assert _verify(readback, world, at=_now(readback, 95)).get('differences') == [
E   AssertionError: assert None == [{'table': 'raw-bucket', 'family': 'raw', 'missing': 0, 'extra': 1}]
E    +  where None = <built-in method get of dict object at 0xf2d9e4a9d580>('differences')
E    +    where <built-in method get of dict object at 0xf2d9e4a9d580> = {'status': 'ready', 'summary': {'objects_verified': 5, 'walks_verified': 4}}.get
E    +      where {'status': 'ready', 'summary': {'objects_verified': 5, 'walks_verified': 4}} = _verify(<module 'migration_readback' from '<scratch>/voc-datalake/scripts/workspaces/migration_readback.py'>, namespace(ws='ws_01M9WS5T672JZFYYN83K1PG53P', s3=<botocore.client.S3 object at 0xf2d9e4f9f770>, store=Store(default_ho...'voc-watermarks')}, workspaces=dynamodb.Table(name='voc-workspaces'), aggregates=dynamodb.Table(name='voc-aggregates')), at='2027-03-20T12:00:00.992346+00:00')
E    +        where '2027-03-20T12:00:00.992346+00:00' = _now(<module 'migration_readback' from '<scratch>/voc-datalake/scripts/workspaces/migration_readback.py'>, 95)
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_readback.py::test_a_raw_copy_carrying_an_old_stamp_is_judged_as_any_other
============================== 1 failed in 1.14s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_readback.py::test_a_raw_copy_carrying_an_old_stamp_is_judged_as_any_other
============================== 1 passed in 1.12s ===============================
```

```
============================== 1 passed in 1.10s ===============================
```

```
============================== 1 passed in 1.17s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (the 'walk.expires and' guard is dropped, so a raw copy carrying an old stamp is judged due like a processed copy and left out instead of counted as one more.).
- **real_path**: it drives the product's own code (migration_readback.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: line 221: assert _verify(readback, world, at=_now(readback, 95)).get('differences') == [{'table': 'raw-bucket', 'family': 'raw', 'missing': 0, 'extra': 1}] fails (the answer is ready, .get gives None); unstamped raw copies are judged UNSTAMPED, so they still match.
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
