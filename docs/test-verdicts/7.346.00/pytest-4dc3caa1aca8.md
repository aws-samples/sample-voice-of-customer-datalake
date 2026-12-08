---
item: 7.346.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_objectives.py::test_the_listing_row_goes_in_before_the_row_it_lists
digest: 77a20fd34287eeb3bf33c4f9d5071240d73d8ba0013a749fb7adfa102f65cde0
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-c/author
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

3h-M2 #5 and #6: the migration's copy into default of a person's objectives (`USERCTX#{sub}` / `config` only; their preferences stay the deployment's) and of the participants (people, address guards, lists and memberships, their listing index rewritten), each partition listed in its store's own index before its rows (the listing-row hook), and a row the index cannot take refusing the step before any write; a project's links are left for the projects' copy.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_objectives.py::test_the_listing_row_goes_in_before_the_row_it_lists
```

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
voc-datalake/lambda/shared/test/test_migrate_copy_objectives.py F        [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_objectives.py:89: in test_the_listing_row_goes_in_before_the_row_it_lists
E   AssertionError: assert 2 < 0
E    +  where 2 = <built-in method index of list object at 0xfb97012f6200>(('WS#ws_01M9ARCS6E3RJCX7TE339DKKJT#USERCTX_SUBS', 'sub-ada'))
E    +    where <built-in method index of list object at 0xfb97012f6200> = [('WS#ws_01M9ARCS6E3RJCX7TE339DKKJT#USERCTX#sub-ada', 'config'), ('WS#ws_01M9ARCS6E3RJCX7TE339DKKJT#USERCTX#sub-ed', '...S#ws_01M9ARCS6E3RJCX7TE339DKKJT#USERCTX_SUBS', 'sub-ada'), ('WS#ws_01M9ARCS6E3RJCX7TE339DKKJT#USERCTX_SUBS', 'sub-ed')].index
E    +  and   0 = <built-in method index of list object at 0xfb97012f6200>(('WS#ws_01M9ARCS6E3RJCX7TE339DKKJT#USERCTX#sub-ada', 'config'))
E    +    where <built-in method index of list object at 0xfb97012f6200> = [('WS#ws_01M9ARCS6E3RJCX7TE339DKKJT#USERCTX#sub-ada', 'config'), ('WS#ws_01M9ARCS6E3RJCX7TE339DKKJT#USERCTX#sub-ed', '...S#ws_01M9ARCS6E3RJCX7TE339DKKJT#USERCTX_SUBS', 'sub-ada'), ('WS#ws_01M9ARCS6E3RJCX7TE339DKKJT#USERCTX_SUBS', 'sub-ed')].index
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_objectives.py::test_the_listing_row_goes_in_before_the_row_it_lists
========================= 1 failed, 1 warning in 0.95s =========================
```

## Green

After `migrate_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_objectives.py .        [100%]
========================= 1 passed, 1 warning in 0.98s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_objectives.py .        [100%]
========================= 1 passed, 1 warning in 0.99s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_objectives.py .        [100%]
========================= 1 passed, 1 warning in 0.83s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

The listing row is put before the row it lists (the stores' order), so a stop between leaves a listed partition with nothing in it, never a copied row default's hard delete cannot find. Red when the listing goes in after.
- **Re-recorded** by voc-eval3/1: Re-recorded at train 8's frozen 884cb3681 (7.365.01, voc-mp-c's no-sub test, edited this file and moved its digest): the verdict's own break replayed on today's code, red at its assertion, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Re-recorded at train 14's frozen 98abe1c11 (voc-mp-d's M2g1 fix moved this test's digest and the lines its recorded break changed): the break remade on today's code, the same change, red at its assertion, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 18 (at a2c912d05) as 7.346.00, for its own evaluator (voc-eval3), at our second split of its moved entries: a later carry (voc-mp-c's wave P1 to P5) edited this test's file or its chain, which moved its digest, and rewrote the lines the earlier Break named. The Break above is the earlier verdict's own wall, refitted to the lines as they are now; the Red and Green are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.346.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.346.00: a later carry rewrote the lines the earlier verdict's break edited, so the Break is that same bug refitted to the code as it is now. The Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
