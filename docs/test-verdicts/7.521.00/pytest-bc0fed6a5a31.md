---
item: 7.521.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_page_renew.py::test_a_hold_taken_while_the_page_writes_leaves_its_checkpoint_unwritten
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_page_renew.py::test_a_hold_taken_while_the_page_writes_leaves_its_checkpoint_unwritten
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 38's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at ecf475a6b.

## Break

The renewal before the checkpoint is replaced by only stamping the pace's clock, so a hold taken while the page writes lets the checkpoint be written.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -2717,7 +2717,7 @@
                          existing=lambda item: store.read_copy(table, item),
                          replace=partial(writes.replace_copy, table) if store.delta else None,
                          **({'transform': transforms[name]} if name in transforms else {}))
-    renew()  # and still this run's before the checkpoint
+    renewed[:] = [now()]  # voc-eval break
     store.put_checkpoint(
         copier.checkpoint_row(ws, table, walked, families, after, pages=page, release=m1.checkout_version(), at=at),
         copier.digest_records(ws, table, walked, page, families))
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_page_renew.py F        [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_page_renew.py:95: in test_a_hold_taken_while_the_page_writes_leaves_its_checkpoint_unwritten
E   AssertionError: assert ('refused', '...tion_lock', 1) == ('refused', '...tion_lock', 0)
E     
E     At index 2 diff: 1 != 0
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_page_renew.py::test_a_hold_taken_while_the_page_writes_leaves_its_checkpoint_unwritten
========================= 1 failed, 1 warning in 0.87s =========================
```

## Green

After `migrate_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_page_renew.py .        [100%]
========================= 1 passed, 1 warning in 0.83s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_page_renew.py .        [100%]
========================= 1 passed, 1 warning in 0.86s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_page_renew.py .        [100%]
========================= 1 passed, 1 warning in 1.13s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A hold taken while the page writes leaves its checkpoint unwritten.
- **Real path.** The real copy steps' row page (scripts/workspaces/migrate_copy.py) against moto's tables, the lock taken over for real; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (the renewal before the checkpoint is replaced by only stamping the pace's clock, so a hold taken while the page writes lets the checkpoint be written), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 38 as 7.521.00 (at ecf475a6b, tree 7b539b1b), the first record of this test. The Break, Red and Green above are this run's.
