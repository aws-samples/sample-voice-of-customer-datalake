---
item: 7.387.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_objects.py::test_the_originals_left_behind_are_counted_across_a_resumed_walk
digest: f3e2dc53ab31dc6e73f8ca69150fe21d6d53dc0ad5d639512464ed982bbe2fd8
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: a2c912d05
tree: 2886c3530112abc8f493d8595f39cf73cf6d4630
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
@@ -2314,7 +2314,7 @@
     renew()  # held still, or the page's checkpoint is not written (an empty page's one check)
     row = copier.checkpoint_row(ws, plan.store_name, plan.step, families, following, pages=page,
                                 release=m1.checkout_version(), at=now().isoformat())
-    store.put_checkpoint({**row, **_left_fields(plan, kept)},
+    store.put_checkpoint({**row, **_left_fields(plan, {})},
                          copier.digest_records(ws, plan.store_name, plan.step, page, families))
     for each in families.values():
         each.digests.clear()  # each page's digests are written once, in its own records
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_objects.py F           [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_objects.py:588: in test_the_originals_left_behind_are_counted_across_a_resumed_walk
E   AssertionError: assert {'raw': 1, 'silver': 0} == {'raw': 2, 'silver': 0}
E     
E     Omitting 1 identical items, use -vv to show
E     Differing items:
E     {'raw': 1} != {'raw': 2}
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_objects.py::test_the_originals_left_behind_are_counted_across_a_resumed_walk
========================= 1 failed, 1 warning in 0.96s =========================
```

## Green

After `migrate_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_objects.py .           [100%]
========================= 1 passed, 1 warning in 0.97s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_objects.py .           [100%]
========================= 1 passed, 1 warning in 0.83s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_objects.py .           [100%]
========================= 1 passed, 1 warning in 0.87s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The originals left behind are counted across a resumed walk.
- **Real path.** The real operator step (`scripts/workspaces/migrate_copy.py objects` and its engine `migration_objects.py`), loaded by path and run against moto's DynamoDB, KMS and S3; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys, counts and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (the checkpoint keeps no count of the originals left behind, so a resumed walk loses them), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/243 on voc-lead's train 14 as 7.387.00 (at 98abe1c11, tree 4e627c84), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 18 (at a2c912d05) as 7.387.00: a later carry (voc-mp-c's wave P1 to P5, E1 and voc-mp-d's slices) edited this test's file or its chain, which moved its digest, and rewrote the lines the earlier Break named. The Break above is the earlier verdict's own wall, refitted to the lines as they are now; the Red and Green are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
