---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_verify_rows.py::test_a_deployment_with_no_migration_key_for_default_refuses_by_name
digest: 89a3d17a960e6e8cf3e14041bdfa903c42ab616e6c45cab7e3519c44da33291f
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_verify_rows.py::test_a_deployment_with_no_migration_key_for_default_refuses_by_name
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

With no migration key verify_rows still refuses but no longer names the reason no_migration_key. (Refitted on the carried tree: verify_settings gained the same refusal line; anchored on verify_rows' next line; the pre-judge broke the same rule before the line moved.) In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_verify.py
+++ b/voc-datalake/scripts/workspaces/migration_verify.py
@@ -211,2 +211,2 @@
-        return {'status': REFUSED, 'reason': NO_MIGRATION_KEY}
-    tables = steps_by_table(store, steps)
+        return {'status': REFUSED}  # voc-eval2 break
+    tables = steps_by_table(store, steps)
```

## Red

```
_____ test_a_deployment_with_no_migration_key_for_default_refuses_by_name ______
<scratch>/voc-datalake/lambda/shared/test/test_migration_verify_rows.py:97: in test_a_deployment_with_no_migration_key_for_default_refuses_by_name
    assert answer == {'status': 'refused', 'reason': 'no_migration_key'}
E   AssertionError: assert {'status': 'refused'} == {'status': 'r...igration_key'}
E     
E     Omitting 1 identical items, use -vv to show
E     Right contains 1 more item:
E     {'reason': 'no_migration_key'}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_verify_rows.py::test_a_deployment_with_no_migration_key_for_default_refuses_by_name
============================== 1 failed in 0.43s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_verify_rows.py::test_a_deployment_with_no_migration_key_for_default_refuses_by_name
============================== 1 passed in 0.41s ===============================
```

```
============================== 1 passed in 0.40s ===============================
```

```
============================== 1 passed in 0.40s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (with no migration key verify_rows still refuses but no longer names the reason no_migration_key. (Refitted on the carried tree: verify_settings gained the same refusal line; anchored on verify_rows' next line; the pre-judge broke the same rule before the line moved.)).
- **real_path**: it drives the product's own code (migration_verify.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert answer == {'status': 'refused', 'reason': 'no_migration_key'} fails with {'status': 'refused'}
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree a760b4aa at a6d0f373d (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
