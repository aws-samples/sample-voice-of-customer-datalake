---
item: 7.369.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_conversations.py::test_the_listing_row_goes_in_before_the_rows_it_lists
digest: df63b37e2177d266b1e834af72a6a09b62d5c9316ecb390708f8459502d7cb7e
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-j/author
sha: 296ec03c9
tree: 61b26226a97ab64bf130423aa71082431de16b50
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

The listing rows are put after the rows they list: `list_page` moved below `copy_page` in `migrate_copy.py` `_copy_one_page`.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -2095,13 +2095,13 @@
         _register_before(store, ws, at, rows, families[name], registered, links, library)
         # Listed first, as the stores do: no copied row default's hard delete cannot find (M2 #4, #5, #6).
         listed_in = copier.listing_table(table, name)
-        copier.list_page(rows, table, name, ws, at, families[name],
-                         put_new=lambda item, listed_in=listed_in: store.put_copy(listed_in, item))
         copier.copy_page(rows, table, name, ws, at, key, families[name],
                          put_new=lambda item: store.put_copy(table, item),
                          existing=lambda item: store.read_copy(table, item),
                          replace=partial(store.replace_copy, table) if store.delta else None,
                          **({'transform': transforms[name]} if name in transforms else {}))
+        copier.list_page(rows, table, name, ws, at, families[name],
+                         put_new=lambda item, listed_in=listed_in: store.put_copy(listed_in, item))
     if copied_now:
         renew()  # and still this run's before the checkpoint
     store.put_checkpoint(
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_conversations.py F     [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_conversations.py:118: in test_the_listing_row_goes_in_before_the_rows_it_lists
E   AssertionError: assert 2 < 0
E    +  where 2 = <built-in method index of list object at 0xf35784610980>(('WS#ws_01M9ARCS6CE5CS0YNV5MFS7F32#CONVERSANTS', 'sub-ada'))
E    +    where <built-in method index of list object at 0xf35784610980> = [('WS#ws_01M9ARCS6CE5CS0YNV5MFS7F32#USER#sub-ada', 'CONV#c1'), ('WS#ws_01M9ARCS6CE5CS0YNV5MFS7F32#USER#sub-ed', 'CONV#...'WS#ws_01M9ARCS6CE5CS0YNV5MFS7F32#CONVERSANTS', 'sub-ada'), ('WS#ws_01M9ARCS6CE5CS0YNV5MFS7F32#CONVERSANTS', 'sub-ed')].index
E    +  and   0 = <built-in method index of list object at 0xf35784610980>(('WS#ws_01M9ARCS6CE5CS0YNV5MFS7F32#USER#sub-ada', 'CONV#c1'))
E    +    where <built-in method index of list object at 0xf35784610980> = [('WS#ws_01M9ARCS6CE5CS0YNV5MFS7F32#USER#sub-ada', 'CONV#c1'), ('WS#ws_01M9ARCS6CE5CS0YNV5MFS7F32#USER#sub-ed', 'CONV#...'WS#ws_01M9ARCS6CE5CS0YNV5MFS7F32#CONVERSANTS', 'sub-ada'), ('WS#ws_01M9ARCS6CE5CS0YNV5MFS7F32#CONVERSANTS', 'sub-ed')].index
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_conversations.py::test_the_listing_row_goes_in_before_the_rows_it_lists
========================= 1 failed, 1 warning in 0.97s =========================
```

## Green

After `migrate_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_conversations.py .     [100%]
========================= 1 passed, 1 warning in 0.93s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_conversations.py .     [100%]
========================= 1 passed, 1 warning in 0.95s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_conversations.py .     [100%]
========================= 1 passed, 1 warning in 0.95s =========================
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
- **Re-recorded** by voc-eval3/1: Re-recorded at train 11's frozen 1454d1a9e (its carries edited this test's file and moved its digest): the verdict's own break replayed on today's code, red at its assertion, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Re-recorded at train 14's frozen 98abe1c11 (voc-mp-d's M2g1 fix moved this test's digest and the lines its recorded break changed): the break remade on today's code, the same change, red at its assertion, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 18 (at a2c912d05) as 7.369.00, for its own evaluator (voc-eval3), at our second split of its moved entries: a later carry (voc-mp-c's wave P1 to P5) edited this test's file or its chain, which moved its digest, and rewrote the lines the earlier Break named. The Break above is the earlier verdict's own wall, refitted to the lines as they are now; the Red and Green are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.369.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.369.00: a later carry rewrote the lines the earlier verdict's break edited, so the Break is that same bug refitted to the code as it is now. The Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
