---
item: 7.346.00
test: voc-datalake/lambda/shared/test/test_migration_copy_listings.py::test_a_family_with_no_listing_puts_nothing_and_shows_no_listing_counts
digest: 9ee4290e4e42c8d59cce00252e855850a019178981a8b9f6c5af1655f73cdffb
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-c/author
sha: f260f3b6c
tree: cca153431ac931ec58d47cdef2107e3df106acd8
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_copy_listings.py::test_a_family_with_no_listing_puts_nothing_and_shows_no_listing_counts
```

## Break

`Counts.as_row` shows the listing counts for every family, not only a listing family's.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_copy.py b/voc-datalake/scripts/workspaces/migration_copy.py
--- a/voc-datalake/scripts/workspaces/migration_copy.py
+++ b/voc-datalake/scripts/workspaces/migration_copy.py
@@ -263,7 +263,7 @@
         row = {'read': self.read, 'copied': self.copied, 'already': self.already, 'changed': self.changed}
         if self.mark is not None:
             row = {**row, self.mark[1]: self.marked}
-        if self.lists:
+        if self.lists or True:
             row = {**row, 'listed': self.listed, 'listed_already': self.listed_already}
         if self.objects:
             row = {**row, 'objects_copied': self.objects_copied, 'objects_already': self.objects_already,
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_copy_listings.py F        [100%]
voc-datalake/lambda/shared/test/test_migration_copy_listings.py:70: in test_a_family_with_no_listing_puts_nothing_and_shows_no_listing_counts
E   AssertionError: assert {'already', '...eady', 'read'} == {'already', '...pied', 'read'}
E     
E     Extra items in the left set:
E     'listed_already'
E     'listed'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migration_copy_listings.py::test_a_family_with_no_listing_puts_nothing_and_shows_no_listing_counts
========================= 1 failed, 1 warning in 0.35s =========================
```

## Green

After `migration_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_copy_listings.py .        [100%]
========================= 1 passed, 1 warning in 0.32s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_copy_listings.py .        [100%]
========================= 1 passed, 1 warning in 0.32s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_copy_listings.py .        [100%]
========================= 1 passed, 1 warning in 0.31s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

A family with no listing puts nothing and shows no listing counts. Red when the counts show for every family.
- **Re-recorded** by voc-eval3/1: Re-recorded at train 14's frozen 98abe1c11 (voc-mp-d's M2g1 fix moved the shared migration test helpers, so this test's digest moved): the verdict's own break replayed on today's code, red at its assertion, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 18 (at a2c912d05) as 7.346.00, for its own evaluator (voc-eval3), at our second split of its moved entries: a later carry (voc-mp-c's wave P1 to P5) edited this test's file or its chain, which moved its digest, and rewrote the lines the earlier Break named. The Break above is the earlier verdict's own wall, refitted to the lines as they are now; the Red and Green are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.346.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
