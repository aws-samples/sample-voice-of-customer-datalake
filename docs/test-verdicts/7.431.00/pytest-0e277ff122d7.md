---
item: 7.431.00
test: voc-datalake/lambda/shared/test/test_migrate_cutover_script.py::test_unfreeze_after_the_mark_refuses_naming_the_rollback
digest: b692183cf9117de9226b6f204b4234f58aaff00350abf5c1bef1a9e7e933c53a
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/m3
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

3h-M3, the cut-over, slice M3-1: the freeze and its lift (docs/multi-workspace.md, "The cut-over mark", step 1).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_cutover_script.py::test_unfreeze_after_the_mark_refuses_naming_the_rollback
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to 5a95690b7 with voc-mp-e-merge's staged files copied in (the item's staged tree, c62a1aa1), on Python 3.15.2. The author's tree was not edited. Recorded for voc-eval2, whose session was not running.

## Break

The unfreeze lifts a freeze after the mark is set (the rollback's to do), its first mark check gone.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_cutover.py b/voc-datalake/scripts/workspaces/migrate_cutover.py
--- a/voc-datalake/scripts/workspaces/migrate_cutover.py
+++ b/voc-datalake/scripts/workspaces/migrate_cutover.py
@@ -1075,8 +1075,6 @@
     frozen = store.freeze_row()
     if frozen is None:
         return report(m1.READY, outcome=NOT_FROZEN)
-    if store.mark_row() is not None:
-        return report(m1.REFUSED, reason=MARKED)
     if not is_m3s(frozen):
         return report(m1.REFUSED, reason=FREEZE_FOREIGN)
     shown = {'freeze_holder': frozen['holder'], 'frozen_at': frozen.get('frozen_at')}
```

## Red

```
___________ test_unfreeze_after_the_mark_refuses_naming_the_rollback ___________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_cutover_script.py:257: in test_unfreeze_after_the_mark_refuses_naming_the_rollback
    assert store.writes() == []
E   AssertionError: assert [('take', 'mi...3', 'marked')] == []
E     
E     Left contains 2 more items, first extra item: ('take', 'migration-m3-abc123')
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_cutover_script.py::test_unfreeze_after_the_mark_refuses_naming_the_rollback
============================== 1 failed in 1.63s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_cutover_script.py::test_unfreeze_after_the_mark_refuses_naming_the_rollback
============================== 1 passed in 1.60s ===============================
```

```
============================== 1 passed in 1.59s ===============================
```

```
============================== 1 passed in 1.59s ===============================
```

## Reasons

- **Tests the item.** Unfreeze after the mark refuses naming the rollback.
- **Real path.** The real cut-over script (scripts/workspaces/migrate_cutover.py) and M1's lock check (migrate_default.py), driven through their own store and against moto for the row's put and delete; only the clock, the sleep and M1's dry run are injected.
- **Not a tautology.** The expected reasons, outcomes and rows are the test's literals or read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (the unfreeze lifts a freeze after the mark is set (the rollback's to do), its first mark check gone), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; the clock and the sleep injected.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 for voc-eval2 (not running), at voc-mp-e's ask, on its staged M3-1 (5a95690b7 plus the staged files after its two review rounds, tree c62a1aa1): re-recorded, since the rounds changed the code under this test (the freeze split into its opening and its held part, the mark and the row read again under the lock, the hold read again after M1, the command line's refusal, the drain's cap). The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.431.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.431.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 28 (at f8fa1920e) as 7.431.00, taken for voc-eval/248 (the Mac's 13:50 split): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree ce091766 at d07d4817f885818a811b738ce093d46a3d95b4aa (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's 00:56 split of d07d4817f's moves.
