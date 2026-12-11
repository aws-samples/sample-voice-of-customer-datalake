---
item: 7.346.00
test: voc-datalake/lambda/shared/test/test_migration_copy_listings.py::test_the_listing_counts_resume_from_the_checkpoint_for_a_listing_family_only
digest: 21e69c38933cd05648a019bdbbe51e0c9fee2bf922e4d4c94a28233759604edc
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_copy_listings.py::test_the_listing_counts_resume_from_the_checkpoint_for_a_listing_family_only
```

## Break

`resumed` marks every family as a listing family.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_copy.py b/voc-datalake/scripts/workspaces/migration_copy.py
--- a/voc-datalake/scripts/workspaces/migration_copy.py
+++ b/voc-datalake/scripts/workspaces/migration_copy.py
@@ -684,7 +684,7 @@
 
     families = {name: Counts(read=counted(name, 'read'), copied=counted(name, 'copied'),
                              already=counted(name, 'already'), changed=counted(name, 'changed'),
-                             lists=name in LISTING_FAMILIES | REGISTERED_FAMILIES, listed=counted(name, 'listed'),
+                             lists=True, listed=counted(name, 'listed'),
                              listed_already=counted(name, 'listed_already'), objects=name in objects,
                              objects_copied=counted(name, 'objects_copied'),
                              objects_already=counted(name, 'objects_already'),
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_copy_listings.py F        [100%]
voc-datalake/lambda/shared/test/test_migration_copy_listings.py:79: in test_the_listing_counts_resume_from_the_checkpoint_for_a_listing_family_only
E   AssertionError: assert 'listed' not in {'read': 1, 'copied': 0, 'already': 0, 'changed': 0, ...}
E    +  where {'read': 1, 'copied': 0, 'already': 0, 'changed': 0, ...} = as_row()
E    +    where as_row = Counts(read=1, copied=0, already=0, changed=0, lists=True, listed=0, listed_already=0, digests=[], objects=False, obje...cts_removed=0, object_digests=[], missing_digests=[], delta=False, recopied=0, objects_recopied=0, mark=None, marked=0).as_row
FAILED voc-datalake/lambda/shared/test/test_migration_copy_listings.py::test_the_listing_counts_resume_from_the_checkpoint_for_a_listing_family_only
========================= 1 failed, 1 warning in 0.37s =========================
```

## Green

After `migration_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_copy_listings.py .        [100%]
========================= 1 passed, 1 warning in 0.34s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_copy_listings.py .        [100%]
========================= 1 passed, 1 warning in 0.34s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_copy_listings.py .        [100%]
========================= 1 passed, 1 warning in 0.34s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

The listing counts resume from the checkpoint for a listing family only. Red when every family is resumed as one.
- **Re-recorded** by voc-eval3/1: Re-recorded at train 14's frozen 98abe1c11 (voc-mp-d's M2g1 fix moved the shared migration test helpers, so this test's digest moved): the verdict's own break replayed on today's code, red at its assertion, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 18 (at a2c912d05) as 7.346.00, for its own evaluator (voc-eval3), at our second split of its moved entries: a later carry (voc-mp-c's wave P1 to P5) edited this test's file or its chain, which moved its digest, and rewrote the lines the earlier Break named. The Break above is the earlier verdict's own wall, refitted to the lines as they are now; the Red and Green are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.346.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.346.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.346.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
