---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_rollback_compare.py::test_an_aws_error_in_a_part_is_the_runs_own_named_by_its_part
digest: 3f09115ab6df7c7fd5fd6442dbbaa15b0e2fa47d272cb07c725242c9771d546e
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_rollback_compare.py::test_an_aws_error_in_a_part_is_the_runs_own_named_by_its_part
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

An AWS error in a part is answered without naming the part (compare_step dropped); both parametrized cases fail. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_rollback_compare.py
+++ b/voc-datalake/scripts/workspaces/migration_rollback_compare.py
@@ -378,1 +378,1 @@
-            return {'status': ERROR, 'error_code': str(m2.m1.s0.error_code(error)), 'compare_step': name}
+            return {'status': ERROR, 'error_code': str(m2.m1.s0.error_code(error))} # voc-eval2 break
```

## Red

```
_ test_an_aws_error_in_a_part_is_the_runs_own_named_by_its_part[throttle-ThrottlingException] _
<scratch>/voc-datalake/lambda/shared/test/test_migration_rollback_compare.py:121: in test_an_aws_error_in_a_part_is_the_runs_own_named_by_its_part
    assert answer == {'status': 'error', 'error_code': code, 'compare_step': 'settings'}
E   AssertionError: assert {'status': 'e...ingException'} == {'status': 'e...': 'settings'}
E     
E     Omitting 2 identical items, use -vv to show
E     Right contains 1 more item:
E     {'compare_step': 'settings'}
E     Use -v to get more diff
_ test_an_aws_error_in_a_part_is_the_runs_own_named_by_its_part[connection-EndpointConnectionError] _
<scratch>/voc-datalake/lambda/shared/test/test_migration_rollback_compare.py:121: in test_an_aws_error_in_a_part_is_the_runs_own_named_by_its_part
    assert answer == {'status': 'error', 'error_code': code, 'compare_step': 'settings'}
E   AssertionError: assert {'status': 'e...nectionError'} == {'status': 'e...': 'settings'}
E     
E     Omitting 2 identical items, use -vv to show
E     Right contains 1 more item:
E     {'compare_step': 'settings'}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_rollback_compare.py::test_an_aws_error_in_a_part_is_the_runs_own_named_by_its_part[throttle-ThrottlingException]
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_rollback_compare.py::test_an_aws_error_in_a_part_is_the_runs_own_named_by_its_part[connection-EndpointConnectionError]
============================== 2 failed in 0.51s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_rollback_compare.py::test_an_aws_error_in_a_part_is_the_runs_own_named_by_its_part[throttle-ThrottlingException]
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_rollback_compare.py::test_an_aws_error_in_a_part_is_the_runs_own_named_by_its_part[connection-EndpointConnectionError]
============================== 2 passed in 0.48s ===============================
```

```
============================== 2 passed in 0.48s ===============================
```

```
============================== 2 passed in 0.48s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (an AWS error in a part is answered without naming the part (compare_step dropped); both parametrized cases fail.).
- **real_path**: it drives the product's own code (migration_rollback_compare.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert answer == {'status': 'error', 'error_code': code, 'compare_step': 'settings'}
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
