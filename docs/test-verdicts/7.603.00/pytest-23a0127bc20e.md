---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_a_function_still_carrying_the_projects_switch_refuses_before_anything_is_written[apply]
digest: a990fb26f4d916eef8273d7e0573364f8ea1eb889a6432cc767b19c12612b2c3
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_a_function_still_carrying_the_projects_switch_refuses_before_anything_is_written[apply]'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

An applied rollback skips the deploy check before anything is written, so with the switch on it compares, undoes, unmarks and drops the links, and is stopped only by the second check before the lift. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migrate_rollback.py
+++ b/voc-datalake/scripts/workspaces/migrate_rollback.py
@@ -236,1 +236,1 @@
-    refused = deploy_refusal(store)   # before anything is written, the dry run's answer too
+    refused = None if apply else deploy_refusal(store)  # voc-eval2 break
```

## Red

```
_ test_a_function_still_carrying_the_projects_switch_refuses_before_anything_is_written[apply] _
<scratch>/voc-datalake/lambda/shared/test/test_migrate_rollback.py:619: in test_a_function_still_carrying_the_projects_switch_refuses_before_anything_is_written
    assert (world.log, world.switch_reads) == ([], 1)   # nothing compared, undone or written
    ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   AssertionError: assert (['compare:mi...ed-links'], 1) == ([], 1)
E     
E     At index 0 diff: ['compare:migration-m3-abc123:ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8', 'unroute:apply', 'reread:migration-m3-abc123:ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8', 'write-back:0', 'unmark', 'drop-saved-links'] != []
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_a_function_still_carrying_the_projects_switch_refuses_before_anything_is_written[apply]
============================== 1 failed in 0.54s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_a_function_still_carrying_the_projects_switch_refuses_before_anything_is_written[apply]
============================== 1 passed in 0.51s ===============================
```

```
============================== 1 passed in 0.50s ===============================
```

```
============================== 1 passed in 0.50s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (an applied rollback skips the deploy check before anything is written, so with the switch on it compares, undoes, unmarks and drops the links, and is stopped only by the second check before the lift.).
- **real_path**: it drives the product's own code (migrate_rollback.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert (world.log, world.switch_reads) == ([], 1)  (in the test function; the first assert still passes: the second check names the same function)
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
