---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_verify_objects_gone.py::test_a_stack_without_its_raw_or_import_bucket_refuses_by_name_never_skips[raw_bucket_name]
digest: 21ced387238634a2b3c044e5bebb4f2adc1d9e3862108ad23b17b7403ff7f4a2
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migration_verify_objects_gone.py::test_a_stack_without_its_raw_or_import_bucket_refuses_by_name_never_skips[raw_bucket_name]'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

The verify skips a walk whose raw or import bucket the stacks lack, instead of refusing it by name. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_verify.py
+++ b/voc-datalake/scripts/workspaces/migration_verify.py
@@ -295,1 +295,1 @@
-            return {'status': REFUSED, 'reason': m2.OBJECTS_BUCKET_MISSING, 'family': walk.family}
+            continue  # voc-eval2 break
```

## Red

```
_ test_a_stack_without_its_raw_or_import_bucket_refuses_by_name_never_skips[raw_bucket_name] _
<scratch>/voc-datalake/lambda/shared/test/test_migration_verify_objects_gone.py:117: in test_a_stack_without_its_raw_or_import_bucket_refuses_by_name_never_skips
    assert verify.verify_objects_gone(store, world.ws, lambda: True) == {
E   AssertionError: assert {'status': 'r...: 'processed'} == {'status': 'r...amily': 'raw'}
E     
E     Omitting 1 identical items, use -vv to show
E     Differing items:
E     {'family': 'processed'} != {'family': 'raw'}
E     {'reason': 'delta_not_done'} != {'reason': 'objects_bucket_missing'}
E     Left contains 1 more item:
E     {'step': 'delta-gone'}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_verify_objects_gone.py::test_a_stack_without_its_raw_or_import_bucket_refuses_by_name_never_skips[raw_bucket_name]
============================== 1 failed in 1.10s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_verify_objects_gone.py::test_a_stack_without_its_raw_or_import_bucket_refuses_by_name_never_skips[raw_bucket_name]
============================== 1 passed in 1.07s ===============================
```

```
============================== 1 passed in 1.11s ===============================
```

```
============================== 1 passed in 1.06s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (the verify skips a walk whose raw or import bucket the stacks lack, instead of refusing it by name.).
- **real_path**: it drives the product's own code (migration_verify.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: The verify equality fails: {'status': 'refused', 'reason': 'delta_not_done', 'step': 'delta-gone', 'family': 'silver'} instead of the objects_bucket_missing refusal for 'raw'. The step's own assertion before it still passes.
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
