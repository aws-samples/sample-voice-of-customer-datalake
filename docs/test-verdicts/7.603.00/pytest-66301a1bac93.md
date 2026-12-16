---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_verify_objects_gone.py::test_a_verify_whose_label_read_fails_names_every_key_gone_no_tombstone_and_says_so
digest: 0c3bcb68d398b5587edf8d8e3163d954cec28eb7132789cc70cd3cc5b081b47d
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_verify_objects_gone.py::test_a_verify_whose_label_read_fails_names_every_key_gone_no_tombstone_and_says_so
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

The verify drops the label read's fault, so its refusal no longer says the labels were unread nor why. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_verify.py
+++ b/voc-datalake/scripts/workspaces/migration_verify.py
@@ -322,1 +322,1 @@
-        labelled, fault = m2.labelled_gone(store, named, ws)
+        labelled, fault = m2.labelled_gone(store, named, ws)[0], None  # voc-eval2 break
```

## Red

```
_ test_a_verify_whose_label_read_fails_names_every_key_gone_no_tombstone_and_says_so _
<scratch>/voc-datalake/lambda/shared/test/test_migration_verify_objects_gone.py:74: in test_a_verify_whose_label_read_fails_names_every_key_gone_no_tombstone_and_says_so
    assert answered(lambda: _verify(verify, world), ClientError, 'a label read that fails') == {
E   AssertionError: assert {'status': 'r...tombstone)'}]} == {'status': 'r...'unread', ...}
E     
E     Omitting 4 identical items, use -vv to show
E     Right contains 2 more items:
E     {'objects_gone_labels': 'unread',
E      'objects_gone_labels_fault': 'aws:ThrottlingException'}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_verify_objects_gone.py::test_a_verify_whose_label_read_fails_names_every_key_gone_no_tombstone_and_says_so
============================== 1 failed in 1.04s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_verify_objects_gone.py::test_a_verify_whose_label_read_fails_names_every_key_gone_no_tombstone_and_says_so
============================== 1 passed in 0.98s ===============================
```

```
============================== 1 passed in 0.96s ===============================
```

```
============================== 1 passed in 1.02s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (the verify drops the label read's fault, so its refusal no longer says the labels were unread nor why.).
- **real_path**: it drives the product's own code (migration_verify.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert answered(lambda: _verify(verify, world), ClientError, 'a label read that fails') == {
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree a760b4aa at a6d0f373d (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
