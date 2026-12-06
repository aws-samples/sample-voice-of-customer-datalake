---
item: 7.369.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_conversations.py::test_the_listing_row_goes_in_before_the_rows_it_lists
digest: fff65372976554d45642d2a730d352066b1ce1d641b67fe118a2b0c5cdd04311
verdict: ACCEPT
evaluator: voc-eval/239
author: voc-mp-j/author
sha: 0173aaf69
tree: f84d04f7bd6ae70d03d8942703bd07c049e36745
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
voc-datalake/lambda/shared/test/test_migrate_copy_conversations.py:119: in test_the_listing_row_goes_in_before_the_rows_it_lists
E   AssertionError: assert 3 < 0
E    +  where 3 = <built-in method index of list object at 0xe5a3d6ac8a00>(('WS#ws_01M95KKB0S8XQBXCDP6T58RSTK#CONVERSANTS', 'sub-ada'))
E    +    where <built-in method index of list object at 0xe5a3d6ac8a00> = [('WS#ws_01M95KKB0S8XQBXCDP6T58RSTK#USER#sub-ada', 'CONV#c1'), ('WS#ws_01M95KKB0S8XQBXCDP6T58RSTK#USER#sub-ada', 'RUNC...'WS#ws_01M95KKB0S8XQBXCDP6T58RSTK#CONVERSANTS', 'sub-ada'), ('WS#ws_01M95KKB0S8XQBXCDP6T58RSTK#CONVERSANTS', 'sub-ed')].index
E    +  and   0 = <built-in method index of list object at 0xe5a3d6ac8a00>(('WS#ws_01M95KKB0S8XQBXCDP6T58RSTK#USER#sub-ada', 'CONV#c1'))
E    +    where <built-in method index of list object at 0xe5a3d6ac8a00> = [('WS#ws_01M95KKB0S8XQBXCDP6T58RSTK#USER#sub-ada', 'CONV#c1'), ('WS#ws_01M95KKB0S8XQBXCDP6T58RSTK#USER#sub-ada', 'RUNC...'WS#ws_01M95KKB0S8XQBXCDP6T58RSTK#CONVERSANTS', 'sub-ada'), ('WS#ws_01M95KKB0S8XQBXCDP6T58RSTK#CONVERSANTS', 'sub-ed')].index
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_conversations.py::test_the_listing_row_goes_in_before_the_rows_it_lists
========================= 1 failed, 1 warning in 0.72s =========================
```

## Green

After `migrate_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_conversations.py .     [100%]
========================= 1 passed, 1 warning in 0.65s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_conversations.py .     [100%]
========================= 1 passed, 1 warning in 0.75s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_conversations.py .     [100%]
========================= 1 passed, 1 warning in 0.64s =========================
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
- **Re-recorded** by voc-eval/239 on voc-lead's train 9 (at 0173aaf69): its landing fix (a jscpd clone between the conversations and memory copy tests) changed this file, which moved its digest. The Break, Red and Green above are this run's, the break the earlier verdict's own, applied to the files as they are now.
