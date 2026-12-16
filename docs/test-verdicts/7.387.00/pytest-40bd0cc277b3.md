---
item: 7.387.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_objects.py::test_the_originals_left_behind_are_counted_across_a_resumed_walk
digest: 4d1ff3284ea0b58918b1d2c9b63d5900cabb2b53a8fbe71a6015fb28f06468cb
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

Slice 3h-M2g2 of the migration into default: the object copy (docs/multi-workspace.md, "What moves: the S3 prefixes").

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_objects.py::test_the_originals_left_behind_are_counted_across_a_resumed_walk
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 14's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 98abe1c11.

## Break

The checkpoint keeps no count of the originals left behind, so a resumed walk loses them.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -3606,7 +3606,7 @@
     renew()  # held still, or the page's checkpoint is not written (an empty page's one check)
     row = copier.checkpoint_row(ws, plan.store_name, walked, families, following, pages=page,
                                 release=m1.checkout_version(), at=now().isoformat())
-    store.put_checkpoint({**row, **_left_fields(plan, kept)},
+    store.put_checkpoint({**row, **_left_fields(plan, {})},
                          copier.digest_records(ws, plan.store_name, walked, page, families))
     for each in families.values():
         each.digests.clear()  # each page's digests are written once, in its own records
```

## Red

```
_______ test_the_originals_left_behind_are_counted_across_a_resumed_walk _______
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_objects.py:588: in test_the_originals_left_behind_are_counted_across_a_resumed_walk
    assert done['left_behind'] == {'raw': 2, 'silver': 0}
E   AssertionError: assert {'raw': 1, 'silver': 0} == {'raw': 2, 'silver': 0}
E     
E     Omitting 1 identical items, use -vv to show
E     Differing items:
E     {'raw': 1} != {'raw': 2}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_objects.py::test_the_originals_left_behind_are_counted_across_a_resumed_walk
============================== 1 failed in 1.29s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_objects.py::test_the_originals_left_behind_are_counted_across_a_resumed_walk
============================== 1 passed in 1.45s ===============================
```

```
============================== 1 passed in 0.98s ===============================
```

```
============================== 1 passed in 1.39s ===============================
```

## Reasons

- **Tests the item.** The originals left behind are counted across a resumed walk.
- **Real path.** The real operator step (`scripts/workspaces/migrate_copy.py objects` and its engine `migration_objects.py`), loaded by path and run against moto's DynamoDB, KMS and S3; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys, counts and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (the checkpoint keeps no count of the originals left behind, so a resumed walk loses them), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/243 on voc-lead's train 14 as 7.387.00 (at 98abe1c11, tree 4e627c84), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 18 (at a2c912d05) as 7.387.00: a later carry (voc-mp-c's wave P1 to P5, E1 and voc-mp-d's slices) edited this test's file or its chain, which moved its digest, and rewrote the lines the earlier Break named. The Break above is the earlier verdict's own wall, refitted to the lines as they are now; the Red and Green are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.387.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.387.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.387.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree 25d6973d at dd2bfd2a0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's split of train 62's records (12-15 22:32), which gave voc-eval2 the entries train 62 alone moved.
