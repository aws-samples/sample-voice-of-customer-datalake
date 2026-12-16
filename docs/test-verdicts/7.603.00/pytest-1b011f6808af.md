---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_routes_participant_tokens.py::test_the_rollbacks_undo_removes_the_stamp_by_the_routes_record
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_routes_participant_tokens.py::test_the_rollbacks_undo_removes_the_stamp_by_the_routes_record
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

The applied undo counts each recorded token but never removes its workspace_id stamp. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_unroute.py
+++ b/voc-datalake/scripts/workspaces/migration_unroute.py
@@ -252,3 +252,3 @@
-            if walk.apply:
-                key = {'pk': str(row['pk']), 'sk': str(row['sk'])}
-                _undone(lambda key=key: walk.store.remove_if(routes.PARTICIPANTS_TABLE, key, WORKSPACE_FIELD,
+            if not walk.apply:  # voc-eval2 break
+                key = {'pk': str(row['pk']), 'sk': str(row['sk'])}
+                _undone(lambda key=key: walk.store.remove_if(routes.PARTICIPANTS_TABLE, key, WORKSPACE_FIELD,
```

## Red

```
________ test_the_rollbacks_undo_removes_the_stamp_by_the_routes_record ________
<scratch>/voc-datalake/lambda/shared/test/test_migration_routes_participant_tokens.py:165: in test_the_rollbacks_undo_removes_the_stamp_by_the_routes_record
    assert {key: row for key, row in after.items() if key != (f'TOKEN#{ROUTED_HASH}', UNSUBSCRIBE_SK)} == {
E   AssertionError: assert {('TOKEN#8038... 'per1', ...}} == {('TOKEN#8038... 'per1', ...}}
E     
E     Omitting 1 identical items, use -vv to show
E     Differing items:
E     {('TOKEN#b14ab63da1ac5b777c278adc989ba9941c3a97ed753f02ce7f946dd3fd1f2778', 'UNSUB'): {'pk': 'TOKEN#b14ab63da1ac5b777c...c3a97ed753f02ce7f946dd3fd1f2778', 'sk': 'UNSUB', 'person_id': 'per1', 'workspace_id': 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'}} != {('TOKEN#b14ab63da1ac5b777c278adc989ba9941c3a97ed753f02ce7f946dd3fd1f2778', 'UNSUB'): {'pk': 'TOKEN#b14ab63da1ac5b777c278adc989ba9941c3a97ed753f02ce7f946dd3fd1f2778', 'sk': 'UNSUB', 'person_id': 'per1'}}
E     {('TOKEN#d9ef4334ec1e720d52182936117c00ed352c044d0f8d46cd845298cbc1869...
E     
E     ...Full output truncated, use '-vv' to show
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_routes_participant_tokens.py::test_the_rollbacks_undo_removes_the_stamp_by_the_routes_record
============================== 1 failed in 0.64s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_routes_participant_tokens.py::test_the_rollbacks_undo_removes_the_stamp_by_the_routes_record
============================== 1 passed in 0.61s ===============================
```

```
============================== 1 passed in 0.62s ===============================
```

```
============================== 1 passed in 0.61s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (the applied undo counts each recorded token but never removes its workspace_id stamp.).
- **real_path**: it drives the product's own code (migration_unroute.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert {key: row for key, row in after.items() if key != (f'TOKEN#{ROUTED_HASH}', UNSUBSCRIBE_SK)} == {
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree a760b4aa at a6d0f373d (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
