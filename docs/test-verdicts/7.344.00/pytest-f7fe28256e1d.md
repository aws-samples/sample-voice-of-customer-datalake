---
item: 7.344.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_members.py::test_a_long_pass_holds_the_lock_once_for_every_add
digest: eb45d15f7ec015afd68b5fc3bfbcf968310945425a5697d0cd713461c5f8c06f
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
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

The migration's last two follow-ups: the lock held per page, and the checkpoint's design text.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_members.py::test_a_long_pass_holds_the_lock_once_for_every_add
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 4's tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 4346cfeed, train 4's frozen tip.

## Break

In `migrate_copy.py` line 415, one condition changed: `if (done % RENEW_EVERY == 0 or done == len(members)) and not store.renew_lock(holder):` becomes `if (done % RENEW_EVERY != 0 or done == len(members)) and not store.renew_lock(holder):`.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -777,7 +777,7 @@
     def add_all() -> None:
         for done, (account, role) in enumerate(members, start=1):
             outcomes.setdefault(store.add_member(ws, account, role), []).append(role)
-            if (done % RENEW_EVERY == 0 or done == len(members)) and not store.renew_lock(holder):
+            if (done % RENEW_EVERY != 0 or done == len(members)) and not store.renew_lock(holder):
                 # The hold was lost (gone stale and taken over while the pass stalled): stop, refused, at once.
                 raise PageLockHeld(MIGRATION_LOCK)
 
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_members.py F           [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_members.py:166: in test_a_long_pass_holds_the_lock_once_for_every_add
E   AssertionError: assert ['take', 'ren... 'renew', ...] == ['take', 'ren...w', 'release']
E     
E     At index 4 diff: 'renew' != 'release'
E     Left contains 55 more items, first extra item: 'renew'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_members.py::test_a_long_pass_holds_the_lock_once_for_every_add
========================= 1 failed, 1 warning in 0.59s =========================
```

## Green

After `migrate_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_members.py .           [100%]
========================= 1 passed, 1 warning in 0.52s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_members.py .           [100%]
========================= 1 passed, 1 warning in 0.51s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_members.py .           [100%]
========================= 1 passed, 1 warning in 0.54s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A long pass holds the lock once for every add.
- **Real path.** The real migration scripts (`scripts/workspaces/migrate_copy.py`, `migration_copy.py`, `migration_families.py`), `shared/migration_lock.py`, `shared/platform_workspaces.py` and voc-retention (`jobs/retention`) over moto tables, Cognito stubbed; nothing of the rule under test mocked.
- **Not a tautology.** The expected verdicts, counts, keys and texts are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (in `migrate_copy.py` line 415, one condition changed: `if (done % RENEW_EVERY == 0 or done == len(members)) and not store.renew_lock(holder):` becomes `if (done % RENEW_EVERY != 0 or done == len(members)) and not store.renew_lock(holder):`), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/233 on voc-lead's train 4 as 7.344.00 (at 4346cfeed, tree 4034be68), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/243 on voc-lead's train 14 (at 98abe1c11) as 7.344.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 18 (at a2c912d05) as 7.344.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.344.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.344.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.344.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
