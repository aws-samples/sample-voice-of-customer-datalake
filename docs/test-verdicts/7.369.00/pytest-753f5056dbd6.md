---
item: 7.369.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_conversations.py::test_the_listing_row_goes_in_before_the_rows_it_lists
digest: eeab74a7e01c6249f52e7894784b6abe6d01979a10a1fcf8838148de2c27a8b3
verdict: ACCEPT
evaluator: voc-eval/238
author: voc-mp-j/author
sha: f926448db
tree: 72706d64348afb92514d4d21b027380eda0b4823
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M2's copy of the conversations (#4 of the M2 split).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_conversations.py::test_the_listing_row_goes_in_before_the_rows_it_lists
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 9's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at f926448db.

## Break

A page copies its rows before it lists their owners, so a stop leaves copies no delete finds.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -1006,12 +1006,12 @@
     for name, rows in by_family.items():
         # Listed first, as the stores do: no copied row default's hard delete cannot find (M2 #4, #5, #6).
         listed_in = copier.listing_table(table, name)
-        copier.list_page(rows, table, name, ws, at, families[name],
-                         put_new=lambda item, listed_in=listed_in: store.put_copy(listed_in, item))
         copier.copy_page(rows, table, name, ws, at, key, families[name],
                          put_new=lambda item: store.put_copy(table, item),
                          existing=lambda item: store.read_copy(table, item),
                          **({'transform': COPY_TRANSFORMS[name]} if name in COPY_TRANSFORMS else {}))
+        copier.list_page(rows, table, name, ws, at, families[name],
+                         put_new=lambda item, listed_in=listed_in: store.put_copy(listed_in, item))
     store.put_checkpoint(
         copier.checkpoint_row(ws, table, step, families, after, pages=page, release=m1.checkout_version(), at=at),
         copier.digest_records(ws, table, step, page, families))
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_conversations.py F     [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_conversations.py:123: in test_the_listing_row_goes_in_before_the_rows_it_lists
E   AssertionError: assert 3 < 0
E    +  where 3 = <built-in method index of list object at 0xf7236deacc40>(('WS#ws_01M95KKB9JYFHPTFW1C8PGMFVE#CONVERSANTS', 'sub-ada'))
E    +    where <built-in method index of list object at 0xf7236deacc40> = [('WS#ws_01M95KKB9JYFHPTFW1C8PGMFVE#USER#sub-ada', 'CONV#c1'), ('WS#ws_01M95KKB9JYFHPTFW1C8PGMFVE#USER#sub-ada', 'RUNC...'WS#ws_01M95KKB9JYFHPTFW1C8PGMFVE#CONVERSANTS', 'sub-ada'), ('WS#ws_01M95KKB9JYFHPTFW1C8PGMFVE#CONVERSANTS', 'sub-ed')].index
E    +  and   0 = <built-in method index of list object at 0xf7236deacc40>(('WS#ws_01M95KKB9JYFHPTFW1C8PGMFVE#USER#sub-ada', 'CONV#c1'))
E    +    where <built-in method index of list object at 0xf7236deacc40> = [('WS#ws_01M95KKB9JYFHPTFW1C8PGMFVE#USER#sub-ada', 'CONV#c1'), ('WS#ws_01M95KKB9JYFHPTFW1C8PGMFVE#USER#sub-ada', 'RUNC...'WS#ws_01M95KKB9JYFHPTFW1C8PGMFVE#CONVERSANTS', 'sub-ada'), ('WS#ws_01M95KKB9JYFHPTFW1C8PGMFVE#CONVERSANTS', 'sub-ed')].index
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_conversations.py::test_the_listing_row_goes_in_before_the_rows_it_lists
========================= 1 failed, 1 warning in 1.11s =========================
```

## Green

After `migrate_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_conversations.py .     [100%]
========================= 1 passed, 1 warning in 1.06s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_conversations.py .     [100%]
========================= 1 passed, 1 warning in 0.98s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_conversations.py .     [100%]
========================= 1 passed, 1 warning in 0.88s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The listing row goes in before the rows it lists.
- **Real path.** The real copy step (`scripts/workspaces/migrate_copy.py`, its engine migration_copy.py and the family table) over moto tables; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, counts and refusal codes are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (a page copies its rows before it lists their owners, so a stop leaves copies no delete finds), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/238 on voc-lead's train 9 as 7.369.00 (at f926448db, tree 72706d64), the first record of this test at its landing number: the Break, Red and Green above are this run's.
