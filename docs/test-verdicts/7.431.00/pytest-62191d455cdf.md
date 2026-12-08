---
item: 7.431.00
test: voc-datalake/lambda/shared/test/test_migrate_cutover_paths.py::test_a_row_an_unfreeze_lifted_before_the_lock_is_put_again
digest: cd087c36a80b788ce463fcc0564f584d920170e7f7bcd1f176b603c47f94ec58
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/m3
sha: a38210c7d
tree: 65a450f7e79e2d810e0b20d1324c45a7c86c52a4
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
@@ -240,9 +240,7 @@
     again."""
     if store.mark_row() is not None:
         return report(m1.REFUSED, reason=MARKED, **shown)
-    frozen = store.freeze_row()
-    if frozen is not None and not is_m3s(frozen):
-        return report(m1.REFUSED, reason=FREEZE_FOREIGN, **shown)
+    frozen = {'holder': holder} if shown.get('resumed') else store.freeze_row()  # voc-eval break: the opening's view
     shown = {**shown, 'resumed': frozen is not None}
     if frozen is None:
         row = freeze_row_for(holder, now(), release=store.release(), operator=store.operator())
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
========================= 1 failed, 1 warning in 0.63s =========================
```

## Green

After `migrate_cutover.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_cutover_paths.py .          [100%]
========================= 1 passed, 1 warning in 0.59s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_cutover_paths.py .          [100%]
========================= 1 passed, 1 warning in 0.58s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_cutover_paths.py .          [100%]
========================= 1 passed, 1 warning in 0.60s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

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
