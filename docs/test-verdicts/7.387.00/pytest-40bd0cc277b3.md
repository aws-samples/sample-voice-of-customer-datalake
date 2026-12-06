---
item: 7.387.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_objects.py::test_the_originals_left_behind_are_counted_across_a_resumed_walk
digest: a80f6d50fc65378f283a57886b32921dc37e1115bcf5814491c5ba522ef59daa
verdict: ACCEPT
evaluator: voc-eval/243
author: voc-mp-d/author
sha: 98abe1c11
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
@@ -1577,7 +1577,7 @@
     renew()  # held still, or the page's checkpoint is not written (an empty page's one check)
     row = copier.checkpoint_row(ws, OBJECTS_STORE, OBJECTS, families, following, pages=page,
                                 release=m1.checkout_version(), at=now().isoformat())
-    store.put_checkpoint({**row, LEFT_BEHIND_FIELD: kept},
+    store.put_checkpoint({**row, LEFT_BEHIND_FIELD: {}},
                          copier.digest_records(ws, OBJECTS_STORE, OBJECTS, page, families))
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
========================= 1 failed, 1 warning in 0.88s =========================
```

## Green

After `migrate_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_objects.py .           [100%]
========================= 1 passed, 1 warning in 0.86s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_objects.py .           [100%]
========================= 1 passed, 1 warning in 0.89s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_objects.py .           [100%]
========================= 1 passed, 1 warning in 0.82s =========================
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
