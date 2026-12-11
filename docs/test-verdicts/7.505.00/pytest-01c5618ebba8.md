---
item: 7.505.00
test: voc-datalake/lambda/shared/test/test_migrate_cutover_close.py::test_a_default_that_is_no_workspace_id_is_named_so
digest: 54c4da88e229c14b1a03a9073668cddbbebf0a8126fd82af0600ef08a04e900b
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/m3
sha: 688a5a0a4
tree: a543effef35e2650fe5631fe1cc747d900fbf677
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

close_held checks only that default is non-empty, so the listing key's ValueError names it default_name_unread

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_cutover.py b/voc-datalake/scripts/workspaces/migrate_cutover.py
--- a/voc-datalake/scripts/workspaces/migrate_cutover.py
+++ b/voc-datalake/scripts/workspaces/migrate_cutover.py
@@ -744,7 +744,7 @@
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
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_cutover_close.py F          [100%]
voc-datalake/lambda/shared/test/test_migrate_cutover_close.py:206: in test_a_default_that_is_no_workspace_id_is_named_so
E   AssertionError: assert ('default_nam...ead', 'close') == ('default_not...ace', 'close')
E     
E     At index 0 diff: 'default_name_unread' != 'default_not_a_workspace'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_cutover_close.py::test_a_default_that_is_no_workspace_id_is_named_so
========================= 1 failed, 1 warning in 0.54s =========================
```

## Green

After `migrate_cutover.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_cutover_close.py .          [100%]
========================= 1 passed, 1 warning in 0.51s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_cutover_close.py .          [100%]
========================= 1 passed, 1 warning in 0.50s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_cutover_close.py .          [100%]
========================= 1 passed, 1 warning in 0.50s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A default that is no workspace id is named so.
- **Real path.** The real close and cut-over (scripts/workspaces/migrate_close.py, migrate_cutover.py, migrate_mark.py) against moto's tables or a recording store; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (close_held checks only that default is non-empty, so the listing key's ValueError names it default_name_unread), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 35 as 7.505.00 (at 033a5de5f, tree ea9696ee), the first record of this test. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.505.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
