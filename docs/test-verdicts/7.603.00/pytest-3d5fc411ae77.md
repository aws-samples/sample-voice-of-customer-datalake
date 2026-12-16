---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_members_settle.py::test_a_write_outside_the_migrations_migrating_default_is_refused
digest: 3b9b5f8e5a548a234f95adf5bc7b97d68acf6fe1a4883fa30ff9de0879ef60ba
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_members_settle.py::test_a_write_outside_the_migrations_migrating_default_is_refused
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

The migration writes' META check passes when the migration created default, whatever its status, so a removal on an active default goes through. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/workspace_members.py
+++ b/voc-datalake/lambda/shared/workspace_members.py
@@ -558,2 +558,2 @@
-    return {'ConditionCheck': {'TableName': table_name, 'Key': {'pk': ws_key(ws), 'sk': 'META'},
-                               'ConditionExpression': '#status = :migrating AND created_by = :actor',
+    return {'ConditionCheck': {'TableName': table_name, 'Key': {'pk': ws_key(ws), 'sk': 'META'},
+                               'ConditionExpression': '#status = :migrating OR created_by = :actor',  # voc-eval2 break
```

## Red

```
_______ test_a_write_outside_the_migrations_migrating_default_is_refused _______
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_members_settle.py:301: in test_a_write_outside_the_migrations_migrating_default_is_refused
    with pytest.raises(NotFoundError):
         ^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   Failed: DID NOT RAISE NotFoundError
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_members_settle.py::test_a_write_outside_the_migrations_migrating_default_is_refused
============================== 1 failed in 0.88s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_members_settle.py::test_a_write_outside_the_migrations_migrating_default_is_refused
============================== 1 passed in 0.73s ===============================
```

```
============================== 1 passed in 0.76s ===============================
```

```
============================== 1 passed in 0.77s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (the migration writes' META check passes when the migration created default, whatever its status, so a removal on an active default goes through.).
- **real_path**: it drives the product's own code (workspace_members.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: the first pytest.raises(NotFoundError) fails with DID NOT RAISE
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree a760b4aa at a6d0f373d (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
