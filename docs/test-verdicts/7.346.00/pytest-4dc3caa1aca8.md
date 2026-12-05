---
item: 7.346.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_objectives.py::test_the_listing_row_goes_in_before_the_row_it_lists
digest: 0331efd6f0c46b4764d130fc24925bd3d1887970a8bb80ecb5da7c44b931f685
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-c/author
sha: 4346cfeeda48c35478e65ac259bfc09d0c5d05ab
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

The three test files run on this break; this test's section, red at its own assertion:

```
_____________ test_the_listing_row_goes_in_before_the_row_it_lists _____________
voc-datalake/lambda/shared/test/test_migrate_copy_objectives.py:89: in test_the_listing_row_goes_in_before_the_row_it_lists
    assert written.index((f'WS#{ws}#USERCTX_SUBS', sub)) < written.index((f'WS#{ws}#USERCTX#{sub}', 'config'))
E   AssertionError: assert 2 < 0
E    +  where 2 = <built-in method index of list object at 0xf13af0fbbcc0>(('WS#ws_01M9316MDQX2609ZB6D3AGFNVX#USERCTX_SUBS', 'sub-ada'))
E    +    where <built-in method index of list object at 0xf13af0fbbcc0> = [('WS#ws_01M9316MDQX2609ZB6D3AGFNVX#USERCTX#sub-ada', 'config'), ('WS#ws_01M9316MDQX2609ZB6D3AGFNVX#USERCTX#sub-ed', '...S#ws_01M9316MDQX2609ZB6D3AGFNVX#USERCTX_SUBS', 'sub-ada'), ('WS#ws_01M9316MDQX2609ZB6D3AGFNVX#USERCTX_SUBS', 'sub-ed')].index
E    +  and   0 = <built-in method index of list object at 0xf13af0fbbcc0>(('WS#ws_01M9316MDQX2609ZB6D3AGFNVX#USERCTX#sub-ada', 'config'))
E    +    where <built-in method index of list object at 0xf13af0fbbcc0> = [('WS#ws_01M9316MDQX2609ZB6D3AGFNVX#USERCTX#sub-ada', 'config'), ('WS#ws_01M9316MDQX2609ZB6D3AGFNVX#USERCTX#sub-ed', '...S#ws_01M9316MDQX2609ZB6D3AGFNVX#USERCTX_SUBS', 'sub-ada'), ('WS#ws_01M9316MDQX2609ZB6D3AGFNVX#USERCTX_SUBS', 'sub-ed')].index

FAILED voc-datalake/lambda/shared/test/test_migrate_copy_objectives.py::test_the_listing_row_goes_in_before_the_row_it_lists
========================= 2 failed, 25 passed in 3.08s =========================
```

## Green

Three runs of the command above after restoring the file (`cmp` equal to the evaluated copy), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_objectives.py .        [100%]

============================== 1 passed in 0.54s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_objectives.py .        [100%]

============================== 1 passed in 0.60s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_objectives.py .        [100%]

============================== 1 passed in 0.61s ===============================
```

## Reasons

The listing row is put before the row it lists (the stores' order), so a stop between leaves a listed partition with nothing in it, never a copied row default's hard delete cannot find. Red when the listing goes in after.
