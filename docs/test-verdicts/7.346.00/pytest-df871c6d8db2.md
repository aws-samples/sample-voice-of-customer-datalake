---
item: 7.346.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_participants.py::test_a_participants_copy_leaves_voc_aggregates_alone
digest: 4e9cfa3f951ef2d8aa9332c922808d1c3d63d995d19bf27e7f821c70327bce0d
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-c/author
sha: 688a5a0a4
tree: a543effef35e2650fe5631fe1cc747d900fbf677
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_participants.py::test_a_participants_copy_leaves_voc_aggregates_alone
```

## Break

The page's listing rows are put into voc-aggregates whatever the step's table, so the participants copy writes its listing rows into voc-aggregates.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -2863,7 +2863,7 @@
         # Listed first, as the stores do: no copied row default's hard delete cannot find (M2 #4, #5, #6).
         listed_in = copier.listing_table(table, name)
         copier.list_page(rows, table, name, ws, at, families[name],
-                         put_new=lambda item, listed_in=listed_in: writes.put_copy(listed_in, item))
+                         put_new=lambda item, listed_in=listed_in: writes.put_copy('voc-aggregates', item))  # voc-eval break
         copier.copy_page(rows, table, name, ws, at, key, families[name],
                          put_new=lambda item: writes.put_copy(table, item),
                          existing=lambda item: store.read_copy(table, item),
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_participants.py F      [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_participants.py:128: in test_a_participants_copy_leaves_voc_aggregates_alone
E   AssertionError: assert {('WS#ws_01M9...67169+00:00'}} == {}
E     
E     Left contains 3 more items:
E     {('WS#ws_01M9JFJY3EWX1RANR0RHDVKYS0#PARTICIPANTS', 'EMAIL#aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa'): {'migrated_at': '2026-12-11T12:00:00.667169+00:00',
E                                                                                                                                    'migrated_from': {'pk': 'EMAIL#aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa'},
E                                                                                                                                    'pk': 'WS#ws_01M9JFJY3EWX1RANR0RHDVKYS0#PARTICIP...
E     
E     ...Full output truncated, use '-vv' to show
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_participants.py::test_a_participants_copy_leaves_voc_aggregates_alone
```

## Green

After `migrate_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_participants.py .      [100%]
========================= 1 passed, 1 warning in 0.82s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_participants.py .      [100%]
========================= 1 passed, 1 warning in 0.90s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_participants.py .      [100%]
========================= 1 passed, 1 warning in 0.80s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

The participants step writes nothing in voc-aggregates but the migration's own records. Red when its listing rows are put there.
- **Re-recorded** by voc-eval3/1: Re-recorded at train 14's frozen 98abe1c11 (voc-mp-d's M2g1 fix moved this test's digest and the lines its recorded break changed): the break remade on today's code, the same change, red at its assertion, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 18 (at a2c912d05) as 7.346.00, for its own evaluator (voc-eval3), at our second split of its moved entries: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.346.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.346.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.346.00, as (A): train 47's carry of this entry was reverted with its support-change record, and its earlier verdict's Break no longer places on the code as it is now (break text found 0 times). The Break is that rule broken at its current place; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
