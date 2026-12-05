---
item: 7.344.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_members.py::test_a_long_pass_holds_the_lock_once_for_every_add
digest: 5278f9359f5f4ce23ae7ef330c70b92d7cb72f83f5c23836c7ea28eebe01e4ae
verdict: ACCEPT
evaluator: voc-eval/233
author: voc-mp-d/author
sha: 4346cfeed
tree: 4034be6836e93bdde0a79e1838789f149f58a2bf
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
@@ -412,7 +412,7 @@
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
========================= 1 failed, 1 warning in 0.46s =========================
```

## Green

After `migrate_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_members.py .           [100%]
========================= 1 passed, 1 warning in 0.41s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_members.py .           [100%]
========================= 1 passed, 1 warning in 0.42s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_members.py .           [100%]
========================= 1 passed, 1 warning in 0.42s =========================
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
