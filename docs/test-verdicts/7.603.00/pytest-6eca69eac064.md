---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migrate_freeze_check_script.py::test_the_openings_close_lifting_the_row_deletes_the_check_too
digest: 124491f517b53d934f40f6a97f6797d9a11984ef171dfd4fe2a2fe0273c81ef7
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/3g3c
sha: d07d4817f885818a811b738ce093d46a3d95b4aa
tree: ce091766a6d89fbce1887c5d370395e3648e6927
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_freeze_check_script.py::test_the_openings_close_lifting_the_row_deletes_the_check_too
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

A freeze lifted by the opening's close keeps its freeze check, so only the ordinary lift deletes it. In the scratch tree:.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_cutover.py b/voc-datalake/scripts/workspaces/migrate_cutover.py
--- a/voc-datalake/scripts/workspaces/migrate_cutover.py
+++ b/voc-datalake/scripts/workspaces/migrate_cutover.py
@@ -383,6 +383,6 @@
         kept = None
     # 7.603.00 (j): the freeze check goes with the row (the close's lift too); one left fires, finds it gone, prints
     # nothing
-    if lifted_now and not store.delete_freeze_check(str(result.get('freeze_holder') or holder)):
+    if lifted_now and 'opening' not in result and not store.delete_freeze_check(str(result.get('freeze_holder') or holder)):  # voc-eval2 break
         result = {**result, 'freeze_check_left': True}
     return {**result, 'freeze_lifted': lifted_now, **({'freeze_kept': kept} if kept else {})}
```

## Red

```
________ test_the_openings_close_lifting_the_row_deletes_the_check_too _________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_freeze_check_script.py:105: in test_the_openings_close_lifting_the_row_deletes_the_check_too
    assert checks.calls == [('delete', FREEZE_ROW['holder'])]
E   AssertionError: assert [] == [('delete', '...-m3-earlier')]
E     
E     Right contains one more item: ('delete', 'migration-m3-earlier')
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_freeze_check_script.py::test_the_openings_close_lifting_the_row_deletes_the_check_too
============================== 1 failed in 1.69s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_freeze_check_script.py::test_the_openings_close_lifting_the_row_deletes_the_check_too
============================== 1 passed in 1.63s ===============================
```

```
============================== 1 passed in 1.66s ===============================
```

```
============================== 1 passed in 1.65s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (a freeze lifted by the opening's close keeps its freeze check, so only the ordinary lift deletes it.).
- **real_path**: it drives the product's own code (migrate_cutover.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert checks.calls == [('delete', 'migration-m3-earlier')] fails with []
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree ce091766 at d07d4817f885818a811b738ce093d46a3d95b4aa (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's 00:56 split of d07d4817f's moves.
