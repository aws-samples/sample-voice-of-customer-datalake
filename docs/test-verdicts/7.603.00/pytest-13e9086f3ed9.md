---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_verify_objects_gone.py::test_a_processed_copy_due_for_the_expiry_runner_is_a_note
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_verify_objects_gone.py::test_a_processed_copy_due_for_the_expiry_runner_is_a_note
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

The verify drops a walk's expired count, so the processed copy due for the expiry runner is no longer noted. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_verify.py
+++ b/voc-datalake/scripts/workspaces/migration_verify.py
@@ -319,2 +319,2 @@
-        if count := int(row.get('expired', 0)):
-            expired[walk.family] = count
+        if count := int(row.get('expired', 0)):
+            pass  # voc-eval2 break
```

## Red

```
__________ test_a_processed_copy_due_for_the_expiry_runner_is_a_note ___________
<scratch>/voc-datalake/lambda/shared/test/test_migration_verify_objects_gone.py:44: in test_a_processed_copy_due_for_the_expiry_runner_is_a_note
    assert _verify(verify, world) == {'status': 'ready', 'summary': {'objects_expired': {'processed': 1}}}
E   AssertionError: assert {'status': 'r...'summary': {}} == {'status': 'r...ocessed': 1}}}
E     
E     Omitting 1 identical items, use -vv to show
E     Differing items:
E     {'summary': {}} != {'summary': {'objects_expired': {'processed': 1}}}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_verify_objects_gone.py::test_a_processed_copy_due_for_the_expiry_runner_is_a_note
============================== 1 failed in 1.06s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_verify_objects_gone.py::test_a_processed_copy_due_for_the_expiry_runner_is_a_note
============================== 1 passed in 1.02s ===============================
```

```
============================== 1 passed in 0.98s ===============================
```

```
============================== 1 passed in 1.06s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (the verify drops a walk's expired count, so the processed copy due for the expiry runner is no longer noted.).
- **real_path**: it drives the product's own code (migration_verify.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: The equality fails: summary {} instead of {'objects_expired': {'processed': 1}}.
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree a760b4aa at a6d0f373d (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
