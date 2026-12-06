---
item: 7.386.00
test: voc-datalake/lambda/jobs/retention/test/test_migration_object_copies.py::test_an_erasure_of_a_deployment_item_deletes_its_objects_copies_in_the_migrating_default[author-Jane]
digest: 78458b4af62c7dd6c808e69650fdcab08fd608b3bde640c125f9dcba8c3a808c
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

Slice 3h-M2g1 of the migration into default: the erasure's reach to default's object copies, built before the copy that makes them (docs/multi-workspace.md, M2).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/jobs/retention/test/test_migration_object_copies.py::test_an_erasure_of_a_deployment_item_deletes_its_objects_copies_in_the_migrating_default[author-Jane]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 14's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 98abe1c11.

## Break

The copies an item's delete removes are not counted in the run's deleted objects.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/copies.py b/voc-datalake/lambda/jobs/retention/copies.py
--- a/voc-datalake/lambda/jobs/retention/copies.py
+++ b/voc-datalake/lambda/jobs/retention/copies.py
@@ -153,7 +153,6 @@
         else:
             copied = self._delete_copies(item, silver=True)
             _, objects = retention.delete_item(self._tables[STORE_FEEDBACK], self._s3, self._bucket, item)
-            objects += copied
             run['deleted_items'] += 1
             if scope is not None:
                 run[WORKSPACE_ITEM_COUNTER] = int(run.get(WORKSPACE_ITEM_COUNTER) or 0) + 1
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_migration_object_copies.py F [100%]
voc-datalake/lambda/jobs/retention/test/test_migration_object_copies.py:111: in test_an_erasure_of_a_deployment_item_deletes_its_objects_copies_in_the_migrating_default
E   AssertionError: assert 3 == (3 + 3)
E    +  where 3 = len(['raw/web/2026/01/01/f1.json', 'raw/web/2026/01/01/f1/0123456789abcdef.json', 'silver/web/f1/20260101T000000000000Z-0a0b0c0d.json'])
E    +  and   3 = len(['ws/ws_01M95KKATK7434STH0G1RQF1KB/raw/web/2026/01/01/f1.json', 'ws/ws_01M95KKATK7434STH0G1RQF1KB/raw/web/2026/01/01/f1/0123456789abcdef.json', 'ws/ws_01M95KKATK7434STH0G1RQF1KB/silver/web/f1/20260101T000000000000Z-0a0b0c0d.json'])
FAILED voc-datalake/lambda/jobs/retention/test/test_migration_object_copies.py::test_an_erasure_of_a_deployment_item_deletes_its_objects_copies_in_the_migrating_default[author-Jane]
========================= 1 failed, 1 warning in 0.54s =========================
```

## Green

After `copies.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_migration_object_copies.py . [100%]
========================= 1 passed, 1 warning in 0.48s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_migration_object_copies.py . [100%]
========================= 1 passed, 1 warning in 0.50s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_migration_object_copies.py . [100%]
========================= 1 passed, 1 warning in 0.49s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** An erasure of a deployment item deletes its objects copies in the migrating default.
- **Real path.** The real retention worker (`lambda/jobs/retention/handler.py`, its copies and the shared retention rules) driven through its handler over moto's DynamoDB and S3; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys, counts and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (the copies an item's delete removes are not counted in the run's deleted objects), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/243 on voc-lead's train 14 as 7.386.00 (at 98abe1c11, tree 4e627c84), the first record of this test at its landing number: the Break, Red and Green above are this run's.
