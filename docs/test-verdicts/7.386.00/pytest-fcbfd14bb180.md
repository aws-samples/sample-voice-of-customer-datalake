---
item: 7.386.00
test: voc-datalake/lambda/jobs/retention/test/test_migration_object_copies.py::test_a_deployment_radar_reviews_copy_goes_with_it
digest: d1f027b1546a45cf46b651c287e458e8f3412f3f2675d9da4baec99a4ba4b808
verdict: ACCEPT
evaluator: voc-eval/244
author: voc-mp-d/author
sha: de1b9b9d9
tree: ac79cf733585e7e2699cc942537962c962e6faa9
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Slice 3h-M2g1 of the migration into default: the erasure's reach to default's object copies, built before the copy that makes them (docs/multi-workspace.md, M2).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_migration_object_copies.py::test_a_deployment_radar_reviews_copy_goes_with_it
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 14's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 98abe1c11.

## Break

A deployment Radar review's delete leaves its copy in the migrating default.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/copies.py b/voc-datalake/lambda/jobs/retention/copies.py
--- a/voc-datalake/lambda/jobs/retention/copies.py
+++ b/voc-datalake/lambda/jobs/retention/copies.py
@@ -154,7 +154,7 @@
         self._whole_upload(item)
         self._import_originals(item)
         if store == STORE_RADAR:
-            copied = self._delete_copies(item, silver=False)
+            copied = 0
             _, objects = retention.delete_radar_item(self._tables[STORE_RADAR], self._s3, self._bucket, item)
             objects += copied
             run['deleted_radar_items'] += 1
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_migration_object_copies.py F [100%]
voc-datalake/lambda/jobs/retention/test/test_migration_object_copies.py:467: in test_a_deployment_radar_reviews_copy_goes_with_it
E   AssertionError: assert {'ws/ws_01M95...9abcdef.json'} == set()
E     
E     Extra items in the left set:
E     'ws/ws_01M95KKAWFXFNZWDHA9XZ4WEBQ/raw/web/2026/01/01/r1/0123456789abcdef.json'
E     Use -v to get more diff
FAILED voc-datalake/lambda/jobs/retention/test/test_migration_object_copies.py::test_a_deployment_radar_reviews_copy_goes_with_it
========================= 1 failed, 1 warning in 0.58s =========================
```

## Green

After `copies.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_migration_object_copies.py . [100%]
========================= 1 passed, 1 warning in 0.53s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_migration_object_copies.py . [100%]
========================= 1 passed, 1 warning in 0.55s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_migration_object_copies.py . [100%]
========================= 1 passed, 1 warning in 0.54s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A deployment radar reviews copy goes with it.
- **Real path.** The real retention worker (`lambda/jobs/retention/handler.py`, its copies and the shared retention rules) driven through its handler over moto's DynamoDB and S3; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys, counts and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (a deployment Radar review's delete leaves its copy in the migrating default), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/243 on voc-lead's train 14 as 7.386.00 (at 98abe1c11, tree 4e627c84), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/244 on voc-lead's train 15 (at de1b9b9d9) as 7.386.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
