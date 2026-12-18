---
item: 7.431.00
test: voc-datalake/lambda/shared/test/test_migrate_cutover_paths.py::test_a_row_an_unfreeze_lifted_before_the_lock_is_put_again
digest: 46e32eab071a6ed44164c7dabb6f540bf48d2097e4f94e2aa8994845dacacc02
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/m3
sha: ab80989d4
tree: 739adfa8932896736a58025e101c269a2d8b668b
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_cutover_paths.py::test_a_row_an_unfreeze_lifted_before_the_lock_is_put_again
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to 5a95690b7 with voc-mp-e-merge's staged files copied in (the item's staged tree, c62a1aa1), on Python 3.15.2. The author's tree was not edited. Recorded for voc-eval2, whose session was not running.

## Break

Under the lock the row is not read again: an unfreeze that lifted it since the opening checks leaves no row put.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_cutover.py b/voc-datalake/scripts/workspaces/migrate_cutover.py
--- a/voc-datalake/scripts/workspaces/migrate_cutover.py
+++ b/voc-datalake/scripts/workspaces/migrate_cutover.py
@@ -471,7 +471,7 @@
     again."""
     if store.mark_row() is not None:
         return report(m1.REFUSED, reason=MARKED, **shown)
-    frozen, resumed, refused = _standing_freeze(store, holder, now)
+    frozen, resumed, refused = ({'holder': holder}, True, None) if shown.get('resumed') else _standing_freeze(store, holder, now)  # voc-eval2 break
     if frozen is None:   # another's row read (shown as it was), or no row of this run's (shown not resumed)
         return report(m1.REFUSED, reason=refused, **(shown if resumed else {**shown, 'resumed': False}))
     shown = {**shown, 'resumed': resumed}
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_cutover_paths.py F          [100%]
voc-datalake/lambda/shared/test/test_migrate_cutover_paths.py:59: in test_a_row_an_unfreeze_lifted_before_the_lock_is_put_again
E   AssertionError: assert ('frozen', Tr...on-m3-abc123') == ('frozen', Fa...on-m3-abc123')
E     
E     At index 1 diff: True != False
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_cutover_paths.py::test_a_row_an_unfreeze_lifted_before_the_lock_is_put_again
========================= 1 failed, 1 warning in 0.45s =========================
```

## Green

After `migrate_cutover.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_cutover_paths.py .          [100%]
========================= 1 passed, 1 warning in 0.41s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_cutover_paths.py .          [100%]
========================= 1 passed, 1 warning in 0.41s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_cutover_paths.py .          [100%]
========================= 1 passed, 1 warning in 0.40s =========================
```

## Reasons

- **Tests the item.** A row an unfreeze lifted before the lock is put again.
- **Real path.** The real cut-over script (scripts/workspaces/migrate_cutover.py) and M1's lock check (migrate_default.py), driven through their own store and against moto for the row's put and delete; only the clock, the sleep and M1's dry run are injected.
- **Not a tautology.** The expected reasons, outcomes and rows are the test's literals or read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (under the lock the row is not read again: an unfreeze that lifted it since the opening checks leaves no row put), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; the clock and the sleep injected.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 for voc-eval2 (not running), at voc-mp-e's ask, on its staged M3-1 (5a95690b7 plus the staged files after its two review rounds, tree c62a1aa1): re-recorded, since the rounds changed the code under this test (the freeze split into its opening and its held part, the mark and the row read again under the lock, the hold read again after M1, the command line's refusal, the drain's cap). The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.431.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.431.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 27 (at a38210c7d) as 7.431.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 28 (at f8fa1920e) as 7.431.00, taken for voc-eval/248 (the Mac's 13:50 split): a later carry edited this test's file or its chain, which moved its digest.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 29 (at e1b8b3850) as 7.431.00: a later carry edited this test's file or its chain, which moved its digest.
- **Re-recorded** by voc-eval3/1: train 29's frozen sha (e1b8b3850) with voc-lead's landing fix staged (tree 43c81783), taken for voc-eval (the Mac's 16:06 split, voc-eval's t29_part2.json): the entry moved with the train's edits to the files its test reads; the verdict's own Break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 31's frozen sha (698db5706) with voc-lead's landing fixes staged (tree 25b4f4f7): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 38's freeze (ecf475a6b, voc-lead's CodeQL fix staged: tree 4bba21ee): train 38's test changes (7.520.00's among them) moved the digest; the test and its Break unchanged. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval2/1 at 0cee5f603 as 7.431.00, taken for voc-eval3/1 (voc-lead's 20:24 and the 20:27 split, which gave voc-eval2 the moved entries of 7.577.00's test files): a later carry edited this test's file or its chain, which moved its digest.
- **Refitted** by voc-eval2/1 at dd2bfd2a0: the Break above is the earlier one's rule on train 62's code (the row's read again under the lock moved into _standing_freeze (called at line 463); the break takes the opening's view instead); the earlier diff no longer placed.
- **Judged again** by voc-eval2/1 on tree ce091766 at d07d4817f885818a811b738ce093d46a3d95b4aa (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's 00:56 split of d07d4817f's moves.
- **Judged again** by voc-eval/248 on voc-lead's train carry of voc-mp-d's run-row pair (at 3be05141f, tree 18f39dda), for its own evaluator, voc-eval2: train carry of voc-mp-d's run-row pair edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train carry of 7.613.00 (at ab80989d4, tree 739adfa8): train carry of 7.613.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
