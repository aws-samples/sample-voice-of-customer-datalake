---
item: 7.369.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_conversations.py::test_the_listing_row_goes_in_before_the_rows_it_lists
digest: e4eae9de98d13c8a4e66115ed41129c25b8567ca3598bf9a7dc141bd5a93225d
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-j/author
sha: dd2bfd2a0
tree: 25d6973d9e1b3ac29043c2697a8645dc1185b541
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

A conversations page puts its copied rows before the listing rows that list them, so a stop leaves copies default's hard delete cannot find.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -3120,13 +3120,13 @@
         _register_before(writes, ws, at, rows, families[name], registered, links, library)
         # Listed first, as the stores do: no copied row default's hard delete cannot find (M2 #4, #5, #6).
         listed_in = copier.listing_table(table, name)
-        copier.list_page(rows, table, name, ws, at, families[name],
-                         put_new=lambda item, listed_in=listed_in: writes.put_copy(listed_in, item))
         copier.copy_page(rows, table, name, ws, at, key, families[name],
                          put_new=lambda item: writes.put_copy(table, item),
                          existing=lambda item: store.read_copy(table, item),
                          replace=partial(writes.replace_copy, table) if store.delta else None,
                          **({'transform': transforms[name]} if name in transforms else {}))
+        copier.list_page(rows, table, name, ws, at, families[name],
+                         put_new=lambda item, listed_in=listed_in: writes.put_copy(listed_in, item))  # voc-eval break
     renew()  # and still this run's before the checkpoint
     store.put_checkpoint(
         copier.checkpoint_row(ws, table, walked, families, after, pages=page, release=m1.checkout_version(), at=at),
```

## Red

```
____________ test_the_listing_row_goes_in_before_the_rows_it_lists _____________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_conversations.py:118: in test_the_listing_row_goes_in_before_the_rows_it_lists
    assert written.index((f'WS#{ws}#CONVERSANTS', sub)) < written.index((f'WS#{ws}#{row["pk"]}', row['sk']))
E   AssertionError: assert 2 < 0
E    +  where 2 = <built-in method index of list object at 0xfaa39a65c100>(('WS#ws_01M9ZBJH54KCWFZSHC2J2E0ECB#CONVERSANTS', 'sub-ada'))
E    +    where <built-in method index of list object at 0xfaa39a65c100> = [('WS#ws_01M9ZBJH54KCWFZSHC2J2E0ECB#USER#sub-ada', 'CONV#c1'), ('WS#ws_01M9ZBJH54KCWFZSHC2J2E0ECB#USER#sub-ed', 'CONV#...'WS#ws_01M9ZBJH54KCWFZSHC2J2E0ECB#CONVERSANTS', 'sub-ada'), ('WS#ws_01M9ZBJH54KCWFZSHC2J2E0ECB#CONVERSANTS', 'sub-ed')].index
E    +  and   0 = <built-in method index of list object at 0xfaa39a65c100>(('WS#ws_01M9ZBJH54KCWFZSHC2J2E0ECB#USER#sub-ada', 'CONV#c1'))
E    +    where <built-in method index of list object at 0xfaa39a65c100> = [('WS#ws_01M9ZBJH54KCWFZSHC2J2E0ECB#USER#sub-ada', 'CONV#c1'), ('WS#ws_01M9ZBJH54KCWFZSHC2J2E0ECB#USER#sub-ed', 'CONV#...'WS#ws_01M9ZBJH54KCWFZSHC2J2E0ECB#CONVERSANTS', 'sub-ada'), ('WS#ws_01M9ZBJH54KCWFZSHC2J2E0ECB#CONVERSANTS', 'sub-ed')].index
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_conversations.py::test_the_listing_row_goes_in_before_the_rows_it_lists
============================== 1 failed in 1.16s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_conversations.py::test_the_listing_row_goes_in_before_the_rows_it_lists
============================== 1 passed in 1.13s ===============================
```

```
============================== 1 passed in 0.87s ===============================
```

```
============================== 1 passed in 1.10s ===============================
```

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
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.369.00, as (A): train 47's carry of this entry was reverted with its support-change record, and its earlier verdict's Break no longer places on the code as it is now (break text found 0 times). The Break is that rule broken at its current place; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree 25d6973d at dd2bfd2a0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's split of train 62's records (12-15 22:32), which gave voc-eval2 the entries train 62 alone moved.
