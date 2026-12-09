---
item: 7.505.00
test: voc-datalake/lambda/shared/test/test_migrate_cutover_close.py::test_a_default_that_is_no_workspace_id_is_named_so
digest: e714d77a6484eca8ab9ee03eb6b1b7a303c2f60da929afaaeb6a13621c137a71
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/m3
sha: 033a5de5f
tree: ea9696eec862c28f09e85e0bed3b5c5a13d20a26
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
@@ -674,7 +674,7 @@
     the freeze row read again to say whether writes opened (``freeze_lifted``: the row gone; round 1's S-1), or
     ``freeze_state: unread`` when that read fails too: ``lifted`` then reports the lift or keeps the row, never a bare
     error over open writes, and an unread row is said, never read as standing."""
-    if not is_workspace_id(default):   # its own name, as mark_held's (the validate's commit review)
+    if not default:  # voc-eval break
         return {'status': m1.REFUSED, 'reason': DEFAULT_NOT_A_WORKSPACE, 'stopped_at': STEP_CLOSE,
                 'freeze_lifted': False}
     try:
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
========================= 1 failed, 1 warning in 0.50s =========================
```

## Green

After `migrate_cutover.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_cutover_close.py .          [100%]
========================= 1 passed, 1 warning in 0.46s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_cutover_close.py .          [100%]
========================= 1 passed, 1 warning in 0.46s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_cutover_close.py .          [100%]
========================= 1 passed, 1 warning in 0.46s =========================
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
