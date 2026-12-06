---
item: 7.369.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_conversations.py::test_the_listing_row_goes_in_before_the_rows_it_lists
digest: ab24ac961cdbf1943f02c5ac3093b47177b92f4a933b182e869a786f4f41df76
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-j/author
sha: 98abe1c1168fd71cfcd6df4c9f2e7b138fbace20
tree: 4e627c849a6d1de034618ed492ec5762aad55473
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
index 1a60c93ff..5646c13d6 100644
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -1411,12 +1411,12 @@ def _copy_one_page(store: Store, step: str, ws: str, key: bytes, families: Mappi
     for name, rows in by_family.items():
         # Listed first, as the stores do: no copied row default's hard delete cannot find (M2 #4, #5, #6).
         listed_in = copier.listing_table(table, name)
-        copier.list_page(rows, table, name, ws, at, families[name],
-                         put_new=lambda item, listed_in=listed_in: store.put_copy(listed_in, item))
         copier.copy_page(rows, table, name, ws, at, key, families[name],
                          put_new=lambda item: store.put_copy(table, item),
                          existing=lambda item: store.read_copy(table, item),
                          **({'transform': transforms[name]} if name in transforms else {}))
+        copier.list_page(rows, table, name, ws, at, families[name],
+                         put_new=lambda item, listed_in=listed_in: store.put_copy(listed_in, item))
     if copied_now:
         renew()  # and still this run's before the checkpoint
     store.put_checkpoint(
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
____________ test_the_listing_row_goes_in_before_the_rows_it_lists _____________
voc-datalake/lambda/shared/test/test_migrate_copy_conversations.py:118: in test_the_listing_row_goes_in_before_the_rows_it_lists
    assert written.index((f'WS#{ws}#CONVERSANTS', sub)) < written.index((f'WS#{ws}#{row["pk"]}', row['sk']))
E   AssertionError: assert 2 < 0
E    +  where 2 = <built-in method index of list object at 0xe1d7645f5d80>(('WS#ws_01M95KKB3FQBZTANA2PFSVJYTQ#CONVERSANTS', 'sub-ada'))
E    +    where <built-in method index of list object at 0xe1d7645f5d80> = [('WS#ws_01M95KKB3FQBZTANA2PFSVJYTQ#USER#sub-ada', 'CONV#c1'), ('WS#ws_01M95KKB3FQBZTANA2PFSVJYTQ#USER#sub-ed', 'CONV#...'WS#ws_01M95KKB3FQBZTANA2PFSVJYTQ#CONVERSANTS', 'sub-ada'), ('WS#ws_01M95KKB3FQBZTANA2PFSVJYTQ#CONVERSANTS', 'sub-ed')].index
E    +  and   0 = <built-in method index of list object at 0xe1d7645f5d80>(('WS#ws_01M95KKB3FQBZTANA2PFSVJYTQ#USER#sub-ada', 'CONV#c1'))
E    +    where <built-in method index of list object at 0xe1d7645f5d80> = [('WS#ws_01M95KKB3FQBZTANA2PFSVJYTQ#USER#sub-ada', 'CONV#c1'), ('WS#ws_01M95KKB3FQBZTANA2PFSVJYTQ#USER#sub-ed', 'CONV#...'WS#ws_01M95KKB3FQBZTANA2PFSVJYTQ#CONVERSANTS', 'sub-ada'), ('WS#ws_01M95KKB3FQBZTANA2PFSVJYTQ#CONVERSANTS', 'sub-ed')].index
---------------------------- Captured stdout setup -----------------------------
{"level":"INFO","location":"create_default:191","message":"Default created for the migration","timestamp":"2026-12-06 12:00:00,627+0000","service":"test-shared","workspace_id":"ws_01M95KKB3FQBZTANA2PFSVJYTQ"}
------------------------------ Captured log setup ------------------------------
INFO     test-shared:platform_workspaces.py:191 Default created for the migration
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_conversations.py::test_the_listing_row_goes_in_before_the_rows_it_lists
============================== 1 failed in 0.85s ===============================
```

## Green

Three runs after restoring (`cmp` equal), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_conversations.py .     [100%]

============================== 1 passed in 0.67s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_conversations.py .     [100%]

============================== 1 passed in 0.66s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_conversations.py .     [100%]

============================== 1 passed in 0.70s ===============================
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
