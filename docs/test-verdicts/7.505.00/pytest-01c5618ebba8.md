---
item: 7.505.00
test: voc-datalake/lambda/shared/test/test_migrate_cutover_close.py::test_a_default_that_is_no_workspace_id_is_named_so
digest: 89fa0a084981b8c81bc0501cafa84ba226a0ce93b68049e1d9b631305e5291d3
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/m3
sha: 4eb4d7caf18563639092f51a545aad77e6f5cd79
tree: a3f426734f65a15a44601bb0b34ac19cccb45081
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M3, the cut-over, slice M3-5: the opening's close, step 7's last part (an operator's script; nothing changes for anyone: run reaches it only through an opening, which needs M3-4's routes, M3-3b's…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_cutover_close.py::test_a_default_that_is_no_workspace_id_is_named_so
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 35's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 033a5de5f.

## Break

Close_held checks only that default is non-empty, so the listing key's ValueError names it default_name_unread.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_cutover.py b/voc-datalake/scripts/workspaces/migrate_cutover.py
--- a/voc-datalake/scripts/workspaces/migrate_cutover.py
+++ b/voc-datalake/scripts/workspaces/migrate_cutover.py
@@ -849,7 +849,7 @@
     ``standing`` or ``unread``; ``freeze_lifted`` only for ``gone``; 7.525.00): ``lifted`` then reports the lift by its
     own read of the row at the run's end, never a bare error over open writes, and an unread row is said, never read as
     standing."""
-    if not is_workspace_id(default):   # its own name, as mark_held's (the validate's commit review)
+    if not default:  # voc-eval break
         return {'status': m1.REFUSED, 'reason': DEFAULT_NOT_A_WORKSPACE, 'stopped_at': STEP_CLOSE,
                 'freeze_lifted': False}
     if listing is None:
```

## Red

```
______________ test_a_default_that_is_no_workspace_id_is_named_so ______________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_cutover_close.py:206: in test_a_default_that_is_no_workspace_id_is_named_so
    assert (answer['reason'], answer['stopped_at']) == ('default_not_a_workspace', 'close')
E   AssertionError: assert ('default_nam...ead', 'close') == ('default_not...ace', 'close')
E     
E     At index 0 diff: 'default_name_unread' != 'default_not_a_workspace'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_cutover_close.py::test_a_default_that_is_no_workspace_id_is_named_so
============================== 1 failed in 1.75s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_cutover_close.py::test_a_default_that_is_no_workspace_id_is_named_so
============================== 1 passed in 1.72s ===============================
```

```
============================== 1 passed in 1.69s ===============================
```

```
============================== 1 passed in 1.72s ===============================
```

## Reasons

- **Tests the item.** A default that is no workspace id is named so.
- **Real path.** The real close and cut-over (scripts/workspaces/migrate_close.py, migrate_cutover.py, migrate_mark.py) against moto's tables or a recording store; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (close_held checks only that default is non-empty, so the listing key's ValueError names it default_name_unread), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 35 as 7.505.00 (at 033a5de5f, tree ea9696ee), the first record of this test. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.505.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 51 (at 724b6aa1f) as 7.505.00: 7.567.00 (9b39c653f, 724b6aa1f) edited this test's file or a test module it imports (test_migrate_cutover_close.py), which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree a3f42673 at 4eb4d7caf18563639092f51a545aad77e6f5cd79 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's 22:48 split of 7.610.00's records.
