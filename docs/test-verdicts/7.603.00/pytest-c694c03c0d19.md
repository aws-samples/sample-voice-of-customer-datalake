---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_readback.py::test_an_engineering_bucket_without_its_delta_walk_refuses_by_its_step
digest: 5ace6d5fb14f07e2d3e5f879ac0175339f950d5ab5ade7d89d51267c91de1838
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_readback.py::test_an_engineering_bucket_without_its_delta_walk_refuses_by_its_step
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

The engineering walk is left out even when the deployment has its bucket, so its step's unfinished delta walk is never checked and the verify passes. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_readback.py
+++ b/voc-datalake/scripts/workspaces/migration_readback.py
@@ -208,1 +208,1 @@
-        if bucket:
+        if bucket and walk.bucket != m2.objects_gone.ENGINEERING_BUCKET:  # voc-eval2 break
```

## Red

```
____ test_an_engineering_bucket_without_its_delta_walk_refuses_by_its_step _____
<scratch>/voc-datalake/lambda/shared/test/test_migration_readback.py:262: in test_an_engineering_bucket_without_its_delta_walk_refuses_by_its_step
    assert _verify(readback, world) == {'status': 'refused', 'reason': 'delta_not_done',
E   AssertionError: assert {'status': 'r...verified': 4}} == {'status': 'r...ring-objects'}
E     
E     Differing items:
E     {'status': 'ready'} != {'status': 'refused'}
E     Left contains 1 more item:
E     {'summary': {'objects_verified': 5, 'walks_verified': 4}}
E     Right contains 3 more items:
E     {'reason': 'delta_not_done',...
E     
E     ...Full output truncated, use '-vv' to show
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_readback.py::test_an_engineering_bucket_without_its_delta_walk_refuses_by_its_step
============================== 1 failed in 1.12s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_readback.py::test_an_engineering_bucket_without_its_delta_walk_refuses_by_its_step
============================== 1 passed in 1.00s ===============================
```

```
============================== 1 passed in 0.95s ===============================
```

```
============================== 1 passed in 0.97s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (the engineering walk is left out even when the deployment has its bucket, so its step's unfinished delta walk is never checked and the verify passes.).
- **real_path**: it drives the product's own code (migration_readback.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert _verify(...) == {'status': 'refused', 'reason': 'delta_not_done', 'table': ENGINEERING_OBJECTS_STORE, ...} fails: {'status': 'ready', 'summary': {'objects_verified': 5, 'walks_verified': 4}}
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree a760b4aa at a6d0f373d (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
