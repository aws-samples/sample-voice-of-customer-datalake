---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_routes_participant_tokens.py::test_each_tokens_index_row_is_put_before_its_stamp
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_routes_participant_tokens.py::test_each_tokens_index_row_is_put_before_its_stamp
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

Each token is stamped before its index row is put in default, so a stamp can land with no index row listing it. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_routes.py
+++ b/voc-datalake/scripts/workspaces/migration_routes.py
@@ -502,4 +502,4 @@
-            store.put_row(PARTICIPANTS_TABLE, index)
-            if not store.set_if_missing(PARTICIPANTS_TABLE, {'pk': str(row['pk']), 'sk': str(row['sk'])},
-                                        WORKSPACE_FIELD, ws):
-                raise RouteStopped(PARTICIPANT_ROW_CHANGED)
+            if not store.set_if_missing(PARTICIPANTS_TABLE, {'pk': str(row['pk']), 'sk': str(row['sk'])},  # voc-eval2 break
+                                        WORKSPACE_FIELD, ws):  # voc-eval2 break
+                raise RouteStopped(PARTICIPANT_ROW_CHANGED)  # voc-eval2 break
+            store.put_row(PARTICIPANTS_TABLE, index)  # voc-eval2 break
```

## Red

```
______________ test_each_tokens_index_row_is_put_before_its_stamp ______________
<scratch>/voc-datalake/lambda/shared/test/test_migration_routes_participant_tokens.py:224: in test_each_tokens_index_row_is_put_before_its_stamp
    assert all(log.index(('index', token)) < log.index(('stamp', token)) for token in (OPT_OUT_HASH, SENT_HASH))
E   assert False
E    +  where False = all(<generator object test_each_tokens_index_row_is_put_before_its_stamp.<locals>.<genexpr> at 0xf8a8776a8b40>)
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_routes_participant_tokens.py::test_each_tokens_index_row_is_put_before_its_stamp
============================== 1 failed in 0.58s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_routes_participant_tokens.py::test_each_tokens_index_row_is_put_before_its_stamp
============================== 1 passed in 0.54s ===============================
```

```
============================== 1 passed in 0.53s ===============================
```

```
============================== 1 passed in 0.53s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (each token is stamped before its index row is put in default, so a stamp can land with no index row listing it.).
- **real_path**: it drives the product's own code (migration_routes.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert all(log.index(('index', token)) < log.index(('stamp', token)) for token in (OPT_OUT_HASH, SENT_HASH))
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree a760b4aa at a6d0f373d (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
