---
item: 7.418.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_company_personas.py::test_each_avatar_is_copied_before_the_row_that_names_it
digest: 39ade98280a14955a4ca1dc8d4e59464f4c40b09d40d8080c47710420fbdd523
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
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

The voc-projects wave: M2's company-personas step copies the deployment's company persona library into default, with each persona's avatar.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_company_personas.py::test_each_avatar_is_copied_before_the_row_that_names_it
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 18's frozen tip with its staged landing fixes (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at a2c912d05.

## Break

A page's rows are written before the objects they name.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -3116,7 +3116,6 @@
     for name, rows in by_family.items():
         # The objects first (P2, P4: each reached by default's prefix sweep, rows or not), so every row put after, a
         # registered item row too, names a copy that is there.
-        _move_objects(store, ws, moves.get(name, ()), key, families[name], renew)
         _register_before(writes, ws, at, rows, families[name], registered, links, library)
         # Listed first, as the stores do: no copied row default's hard delete cannot find (M2 #4, #5, #6).
         listed_in = copier.listing_table(table, name)
@@ -3126,6 +3126,7 @@
                          existing=lambda item: store.read_copy(table, item),
                          replace=partial(writes.replace_copy, table) if store.delta else None,
                          **({'transform': transforms[name]} if name in transforms else {}))
+        _move_objects(store, ws, moves.get(name, ()), key, families[name], renew)  # voc-eval break
     renew()  # and still this run's before the checkpoint
     store.put_checkpoint(
         copier.checkpoint_row(ws, table, walked, families, after, pages=page, release=m1.checkout_version(), at=at),
```

## Red

```
___________ test_each_avatar_is_copied_before_the_row_that_names_it ____________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_company_personas.py:163: in test_each_avatar_is_copied_before_the_row_that_names_it
    assert order.index(f'object {FOLDER_AVATAR} {FAMILY}') < order.index('row PERSONA#per_a')
E   AssertionError: assert 4 < 1
E    +  where 4 = <built-in method index of list object at 0xe73be07bb800>('object avatars/per_a/0123456789abcdef01234567.jpeg company_personas')
E    +    where <built-in method index of list object at 0xe73be07bb800> = ['row META', 'row PERSONA#per_a', 'row PERSONA#per_b', 'row PERSONA#per_c', 'object avatars/per_a/0123456789abcdef01234567.jpeg company_personas', 'object avatars/per_b.png company_personas'].index
E    +  and   1 = <built-in method index of list object at 0xe73be07bb800>('row PERSONA#per_a')
E    +    where <built-in method index of list object at 0xe73be07bb800> = ['row META', 'row PERSONA#per_a', 'row PERSONA#per_b', 'row PERSONA#per_c', 'object avatars/per_a/0123456789abcdef01234567.jpeg company_personas', 'object avatars/per_b.png company_personas'].index
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_company_personas.py::test_each_avatar_is_copied_before_the_row_that_names_it
============================== 1 failed in 0.97s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_company_personas.py::test_each_avatar_is_copied_before_the_row_that_names_it
============================== 1 passed in 1.16s ===============================
```

```
============================== 1 passed in 1.56s ===============================
```

```
============================== 1 passed in 2.94s ===============================
```

## Reasons

- **Tests the item.** Each avatar is copied before the row that names it.
- **Real path.** The real operator step (`migrate_copy.py`'s company_personas step, `migration_library.py`, the row-object path) against moto; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys, counts and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (a page's rows are written before the objects they name), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 18 as 7.418.00 (at a2c912d05, tree 2886c353), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.418.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, each of its hunks applied in turn to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.418.00: a later carry rewrote the lines the earlier verdict's break edited, so the Break is that same bug refitted to the code as it is now. The Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Replayed** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.418.00, a pick of the carry's seeded audit: the support-change record carried this entry, and its earlier verdict's Break no longer places on the code as it is now (2 hunks); the same rule broken at its current place is red at the test's own assertion. The Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree 25d6973d at dd2bfd2a0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's split of train 62's records (12-15 22:32), which gave voc-eval2 the entries train 62 alone moved.
