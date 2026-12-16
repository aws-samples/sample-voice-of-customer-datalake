---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_members_settle.py::test_each_write_answers_what_it_did
digest: 2c29b611297fe5b346dce68b504f97850b8329e14d6518e5ad68d0fc17a37cf2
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_members_settle.py::test_each_write_answers_what_it_did
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

A removal that went through answers that the member had changed, not that it removed them. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/workspace_members.py
+++ b/voc-datalake/lambda/shared/workspace_members.py
@@ -606,1 +606,1 @@
-    return changed or MIGRATION_REMOVED
+    return changed or MIGRATION_CHANGED  # voc-eval2 break
```

## Red

```
_____________________ test_each_write_answers_what_it_did ______________________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_members_settle.py:322: in test_each_write_answers_what_it_did
    assert answered(lambda: remove_migration_member(table, world.ws, 'sub-bob', 'editor', MIGRATION_ACTOR),
E   AssertionError: assert 'changed' == 'removed'
E     
E     - removed
E     + changed
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_members_settle.py::test_each_write_answers_what_it_did
============================== 1 failed in 0.85s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_members_settle.py::test_each_write_answers_what_it_did
============================== 1 passed in 0.93s ===============================
```

```
============================== 1 passed in 0.99s ===============================
```

```
============================== 1 passed in 0.81s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (a removal that went through answers that the member had changed, not that it removed them.).
- **real_path**: it drives the product's own code (workspace_members.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert remove_migration_member(...) == MIGRATION_REMOVED fails: got 'changed'
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
