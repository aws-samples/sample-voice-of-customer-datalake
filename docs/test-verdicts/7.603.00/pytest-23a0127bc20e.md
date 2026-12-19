---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_a_function_still_carrying_the_projects_switch_refuses_before_anything_is_written[apply]
digest: f57ffe0426d5605a88d9cefa1f028b55560ad030492299f4653497f07f370588
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/3g3c
sha: e25cf6149
tree: c3c8540fc1306be5483958bff5eed7c0f6b85998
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

An applied rollback reads the deploy neither before anything is written nor again under its lock.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_rollback.py b/voc-datalake/scripts/workspaces/migrate_rollback.py
--- a/voc-datalake/scripts/workspaces/migrate_rollback.py
+++ b/voc-datalake/scripts/workspaces/migrate_rollback.py
@@ -257,7 +257,7 @@
         return report(**checked)
     shown = {key: checked[key] for key in ('workspace_id', 'freeze_holder', cutover.HOLD_UNTIL, TAIL)
              if key in checked}
-    refused = deploy_refusal(store)   # before anything is written, the dry run's too
+    refused = None if apply else deploy_refusal(store)  # voc-eval break
     if refused is not None:
         return report(**refused, **shown)
     shown.update(undo_warning(store, checked))
@@ -286,7 +286,7 @@
     shown = {key: again[key] for key in ('workspace_id', 'freeze_holder', cutover.HOLD_UNTIL, TAIL) if key in again}
     # (7.610.00) the deploy read again under the lock, as resume reads it: the release and the switch, then the TTL
     # named (never on the tail, which undoes no route)
-    refused = deploy_refusal(store)
+    refused = None  # voc-eval break
     if refused is not None:
         return report(**refused, **shown)
     warned = undo_warning(store, again)
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_rollback.py F               [100%]
voc-datalake/lambda/shared/test/test_migrate_rollback.py:642: in test_a_function_still_carrying_the_projects_switch_refuses_before_anything_is_written
E   AssertionError: assert (['compare:mi...ed-links'], 1) == ([], 1)
E     
E     At index 0 diff: ['compare:migration-m3-abc123:ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8', 'unroute:apply', 'reread:migration-m3-abc123:ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8', 'write-back:0', 'unmark', 'drop-saved-links'] != []
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_a_function_still_carrying_the_projects_switch_refuses_before_anything_is_written[apply]
========================= 1 failed, 1 warning in 0.52s =========================
```

## Green

After `migrate_rollback.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_rollback.py .               [100%]
========================= 1 passed, 1 warning in 0.43s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_rollback.py .               [100%]
========================= 1 passed, 1 warning in 0.43s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_rollback.py .               [100%]
========================= 1 passed, 1 warning in 0.44s =========================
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
- **Judged again** by voc-eval2/1 on tree a760b4aa at a6d0f373d (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's 7.610.00 carry (at 46489e50f, tree 2f0adac5): 7.610.00 edited this test's file or a module it reads, which moved its digest, and rewrote the line the earlier Break was on. So the Break above is the earlier verdict's rule written again on today's line, the same product rule broken the same way; the Red and Green are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.610.00's carry (at 0d356a131, tree cef37354): train 7.610.00's carry edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's carry of voc-mp-d's four at ab314f681 (tree 7f93c54a): the carry moved this test's digest, and the earlier verdict's Break no longer places on the moved code. The Break above is the same rule re-placed on today's code; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149, tree c3c8540f): train 7.616.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
