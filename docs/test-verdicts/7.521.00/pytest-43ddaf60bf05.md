---
item: 7.521.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_page_renew.py::test_a_plain_page_run_past_the_stale_window_writes_nothing_once_its_hold_is_taken
digest: 425eadd22ac93091fa76f7a550c810db7450d575b20080ae0462be65b6ad402b
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-h
sha: ecf475a6b
tree: 7b539b1bc82e967b38624ea3acf004e3bd66d62a
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M2/M3: a copy step's row page renews its hold before its first write and before its checkpoint, every page (a correctness fix found in review).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_page_renew.py::test_a_plain_page_run_past_the_stale_window_writes_nothing_once_its_hold_is_taken
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 38's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at ecf475a6b.

## Break

renew() inside _copy_one_page never raises on a lost hold, so the page writes its items and checkpoint under another holder.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -2681,7 +2681,7 @@
         # Before the page's first item write and its checkpoint, before a paced write (``_paced_writes``), and
         # before each write of a feedback item's object copied now (``_object_ready``), as the object copy's own page:
         # a hold found lost stops the page there.
-        if not store.renew_lock(holder):
+        if not store.renew_lock(holder) and False:  # voc-eval break
             raise PageLockHeld(MIGRATION_LOCK)
         renewed[:] = [now()]
 
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_page_renew.py F        [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_page_renew.py:73: in test_a_plain_page_run_past_the_stale_window_writes_nothing_once_its_hold_is_taken
E   AssertionError: assert ('refused', '...tion_lock', 1) == ('refused', '...tion_lock', 0)
E     
E     At index 2 diff: 1 != 0
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_page_renew.py::test_a_plain_page_run_past_the_stale_window_writes_nothing_once_its_hold_is_taken
========================= 1 failed, 1 warning in 0.82s =========================
```

## Green

After `migrate_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_page_renew.py .        [100%]
========================= 1 passed, 1 warning in 0.87s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_page_renew.py .        [100%]
========================= 1 passed, 1 warning in 0.78s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_page_renew.py .        [100%]
========================= 1 passed, 1 warning in 0.78s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A plain page run past the stale window writes nothing once its hold is taken.
- **Real path.** The real copy steps' row page (scripts/workspaces/migrate_copy.py) against moto's tables, the lock taken over for real; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (renew() inside _copy_one_page never raises on a lost hold, so the page writes its items and checkpoint under another holder), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 38 as 7.521.00 (at ecf475a6b, tree 7b539b1b), the first record of this test. The Break, Red and Green above are this run's.
