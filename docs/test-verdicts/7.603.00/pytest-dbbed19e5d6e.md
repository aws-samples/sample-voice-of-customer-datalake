---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migrate_rollback_unsubscribes.py::test_an_audit_row_already_there_is_never_overwritten
digest: 2c6283258fc7ebdc0e8d94c971cc4c830fbaeb73c4fb69fd0ba471d9b25d0856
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_rollback_unsubscribes.py::test_an_audit_row_already_there_is_never_overwritten
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

The audit row is put unconditionally, so an earlier audit row is overwritten and the person written back. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migrate_rollback.py
+++ b/voc-datalake/scripts/workspaces/migrate_rollback.py
@@ -412,1 +412,1 @@
-{'Put': {'TableName': table, 'ConditionExpression': 'attribute_not_exists(pk)',
+{'Put': {'TableName': table, # voc-eval2 break
```

## Red

```
_____________ test_an_audit_row_already_there_is_never_overwritten _____________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_rollback_unsubscribes.py:178: in test_an_audit_row_already_there_is_never_overwritten
    assert counts == {'unsubscribes_written_back': 0, 'unsubscribes_already': 0,
E   AssertionError: assert {'unsubscribe...s_already': 0} == {'unsubscribe...ledException'}
E     
E     Omitting 1 identical items, use -vv to show
E     Differing items:
E     {'unsubscribes_written_back': 1} != {'unsubscribes_written_back': 0}
E     Right contains 1 more item:
E     {'error_code': 'TransactionCanceledException'}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_rollback_unsubscribes.py::test_an_audit_row_already_there_is_never_overwritten
============================== 1 failed in 0.80s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_rollback_unsubscribes.py::test_an_audit_row_already_there_is_never_overwritten
============================== 1 passed in 0.77s ===============================
```

```
============================== 1 passed in 0.76s ===============================
```

```
============================== 1 passed in 0.80s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (the audit row is put unconditionally, so an earlier audit row is overwritten and the person written back.).
- **real_path**: it drives the product's own code (migrate_rollback.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert counts == {'unsubscribes_written_back': 0, 'unsubscribes_already': 0,
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree a760b4aa at a6d0f373d (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
