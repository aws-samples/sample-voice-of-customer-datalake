---
item: 7.346.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_objectives.py::test_the_listing_row_goes_in_before_the_row_it_lists
digest: b1fc7d6498db7c9dd75904af8c1da91ddd6a6d69bc5e1bf66f1325da4aaaf39a
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-c/author
sha: 884cb36817ca2b9c88c1f4166c42ad2fdb9ecfd0
tree: c84fd4a8e0ce9c159a9bdcd1b715ac2c80ef8355
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M2 #5 and #6: the migration's copy into default of a person's objectives (`USERCTX#{sub}` / `config` only; their preferences stay the deployment's) and of the participants (people, address guards, lists and memberships, their listing index rewritten), each partition listed in its store's own index before its rows (the listing-row hook), and a row the index cannot take refusing the step before any write; a project's links are left for the projects' copy.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_objectives.py::test_the_listing_row_goes_in_before_the_row_it_lists
```

## Break

The listing rows are put after the rows they list: `list_page` moved below `copy_page` in `migrate_copy.py` `_copy_one_page`. In my scratch tree at train 4's frozen sha (4346cfeed, voc-mp-work's HEAD); restored and checked byte for byte. The operator's migration code under voc-datalake/scripts/workspaces/.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
index 8ee0b0409..6dc56d9f7 100644
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -683,11 +683,11 @@ def _copy_one_page(store: Store, step: str, ws: str, key: bytes, families: Mappi
             transform(copier.copied_item(row, table, name, ws, at))
     for name, rows in by_family.items():
         # Listed first, as the stores do: no copied row default's hard delete cannot find (M2 #5, #6).
-        copier.list_page(rows, table, name, ws, at, families[name], put_new=lambda item: store.put_copy(table, item))
         copier.copy_page(rows, table, name, ws, at, key, families[name],
                          put_new=lambda item: store.put_copy(table, item),
                          existing=lambda item: store.read_copy(table, item),
                          **({'transform': COPY_TRANSFORMS[name]} if name in COPY_TRANSFORMS else {}))
+        copier.list_page(rows, table, name, ws, at, families[name], put_new=lambda item: store.put_copy(table, item))
     store.put_checkpoint(
         copier.checkpoint_row(ws, table, step, families, after, pages=page, release=m1.checkout_version(), at=at),
         copier.digest_records(ws, table, step, page, families))
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_____________ test_the_listing_row_goes_in_before_the_row_it_lists _____________
voc-datalake/lambda/shared/test/test_migrate_copy_objectives.py:89: in test_the_listing_row_goes_in_before_the_row_it_lists
    assert written.index((f'WS#{ws}#USERCTX_SUBS', sub)) < written.index((f'WS#{ws}#USERCTX#{sub}', 'config'))
E   AssertionError: assert 2 < 0
E    +  where 2 = <built-in method index of list object at 0xe6e7137269c0>(('WS#ws_01M95KKB1CSTRFFY29AYD88BMF#USERCTX_SUBS', 'sub-ada'))
E    +    where <built-in method index of list object at 0xe6e7137269c0> = [('WS#ws_01M95KKB1CSTRFFY29AYD88BMF#USERCTX#sub-ada', 'config'), ('WS#ws_01M95KKB1CSTRFFY29AYD88BMF#USERCTX#sub-ed', '...S#ws_01M95KKB1CSTRFFY29AYD88BMF#USERCTX_SUBS', 'sub-ada'), ('WS#ws_01M95KKB1CSTRFFY29AYD88BMF#USERCTX_SUBS', 'sub-ed')].index
E    +  and   0 = <built-in method index of list object at 0xe6e7137269c0>(('WS#ws_01M95KKB1CSTRFFY29AYD88BMF#USERCTX#sub-ada', 'config'))
E    +    where <built-in method index of list object at 0xe6e7137269c0> = [('WS#ws_01M95KKB1CSTRFFY29AYD88BMF#USERCTX#sub-ada', 'config'), ('WS#ws_01M95KKB1CSTRFFY29AYD88BMF#USERCTX#sub-ed', '...S#ws_01M95KKB1CSTRFFY29AYD88BMF#USERCTX_SUBS', 'sub-ada'), ('WS#ws_01M95KKB1CSTRFFY29AYD88BMF#USERCTX_SUBS', 'sub-ed')].index
---------------------------- Captured stdout setup -----------------------------
{"level":"INFO","location":"create_default:191","message":"Default created for the migration","timestamp":"2026-12-06 12:00:00,560+0000","service":"test-shared","workspace_id":"ws_01M95KKB1CSTRFFY29AYD88BMF"}
------------------------------ Captured log setup ------------------------------
INFO     test-shared:platform_workspaces.py:191 Default created for the migration
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_objectives.py::test_the_listing_row_goes_in_before_the_row_it_lists
============================== 1 failed in 0.69s ===============================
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

voc-datalake/lambda/shared/test/test_migrate_copy_objectives.py .        [100%]

============================== 1 passed in 0.66s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_objectives.py .        [100%]

============================== 1 passed in 0.65s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_objectives.py .        [100%]

============================== 1 passed in 0.63s ===============================
```

## Reasons

The listing row is put before the row it lists (the stores' order), so a stop between leaves a listed partition with nothing in it, never a copied row default's hard delete cannot find. Red when the listing goes in after.
- **Re-recorded** by voc-eval3/1: Re-recorded at train 8's frozen 884cb3681 (7.365.01, voc-mp-c's no-sub test, edited this file and moved its digest): the verdict's own break replayed on today's code, red at its assertion, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Red and Green above are this run's.
