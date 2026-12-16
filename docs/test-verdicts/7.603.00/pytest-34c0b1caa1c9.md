---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_routes_participant_tokens.py::test_the_stores_stamp_refuses_a_row_whose_workspace_is_stored_null
digest: ad6a7737d33179eb1ff73123d6a8d3881bc7691db354ed6c96d87c9c0984ab54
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_routes_participant_tokens.py::test_the_stores_stamp_refuses_a_row_whose_workspace_is_stored_null
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

The store's stamp no longer requires the workspace attribute to be absent, so a row whose workspace is stored null is stamped. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_routes.py
+++ b/voc-datalake/scripts/workspaces/migration_routes.py
@@ -898,1 +898,1 @@
-ConditionExpression='attribute_exists(#pk) AND attribute_not_exists(#attribute)',
+ConditionExpression='attribute_exists(#pk)', # voc-eval2 break
```

## Red

```
______ test_the_stores_stamp_refuses_a_row_whose_workspace_is_stored_null ______
<scratch>/voc-datalake/lambda/shared/test/test_migration_routes_participant_tokens.py:255: in test_the_stores_stamp_refuses_a_row_whose_workspace_is_stored_null
    assert store.set_if_missing(PARTICIPANTS, dead, 'workspace_id', WS) is False
E   AssertionError: assert True is False
E    +  where True = <function dynamodb_store.<locals>.set_if_missing at 0xe5e2c0c76560>('voc-participants', {'pk': 'TOKEN#ffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff', 'sk': 'UNSUB'}, 'workspace_id', 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8')
E    +    where <function dynamodb_store.<locals>.set_if_missing at 0xe5e2c0c76560> = Store(query_page=<function dynamodb_store.<locals>.query_page at 0xe5e2c0c23ed0>, scan_page=<function dynamodb_store.<...ore.<locals>.<lambda> at 0xe5e2c0c768d0>, delete_control=<function dynamodb_store.<locals>.<lambda> at 0xe5e2c0c76980>).set_if_missing
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_routes_participant_tokens.py::test_the_stores_stamp_refuses_a_row_whose_workspace_is_stored_null
============================== 1 failed in 0.57s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_routes_participant_tokens.py::test_the_stores_stamp_refuses_a_row_whose_workspace_is_stored_null
============================== 1 passed in 0.56s ===============================
```

```
============================== 1 passed in 0.56s ===============================
```

```
============================== 1 passed in 0.56s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (the store's stamp no longer requires the workspace attribute to be absent, so a row whose workspace is stored null is stamped.).
- **real_path**: it drives the product's own code (migration_routes.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert store.set_if_missing(PARTICIPANTS, dead, 'workspace_id', WS) is False
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree a760b4aa at a6d0f373d (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
