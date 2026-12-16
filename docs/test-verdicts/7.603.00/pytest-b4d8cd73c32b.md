---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_routes_participant_tokens.py::test_after_the_route_an_unsubscribe_by_a_deployment_token_reaches_defaults_copy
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_routes_participant_tokens.py::test_after_the_route_an_unsubscribe_by_a_deployment_token_reaches_defaults_copy
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

Only RESPONSE tokens (with an ask) are listed and stamped, so an unsubscribe token stays the deployment's and its opt-out never reaches default's copy. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_routes.py
+++ b/voc-datalake/scripts/workspaces/migration_routes.py
@@ -501,2 +501,2 @@
-        if apply:
-            store.put_row(PARTICIPANTS_TABLE, index)
+        if apply and 'ask_id' in row:  # voc-eval2 break
+            store.put_row(PARTICIPANTS_TABLE, index)
```

## Red

```
_ test_after_the_route_an_unsubscribe_by_a_deployment_token_reaches_defaults_copy _
<scratch>/voc-datalake/lambda/shared/test/test_migration_routes_participant_tokens.py:130: in test_after_the_route_an_unsubscribe_by_a_deployment_token_reaches_defaults_copy
    assert scope == WorkspaceScope(WS)
E   AssertionError: assert None == WorkspaceScope(ws='ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8')
E    +  where WorkspaceScope(ws='ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8') = WorkspaceScope('ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8')
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_routes_participant_tokens.py::test_after_the_route_an_unsubscribe_by_a_deployment_token_reaches_defaults_copy
============================== 1 failed in 0.56s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_routes_participant_tokens.py::test_after_the_route_an_unsubscribe_by_a_deployment_token_reaches_defaults_copy
============================== 1 passed in 0.54s ===============================
```

```
============================== 1 passed in 0.54s ===============================
```

```
============================== 1 passed in 0.54s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (only RESPONSE tokens (with an ask) are listed and stamped, so an unsubscribe token stays the deployment's and its opt-out never reaches default's copy.).
- **real_path**: it drives the product's own code (migration_routes.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert scope == WorkspaceScope(WS)
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree a760b4aa at a6d0f373d (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
