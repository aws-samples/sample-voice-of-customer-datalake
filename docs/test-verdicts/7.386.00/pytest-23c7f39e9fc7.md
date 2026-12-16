---
item: 7.386.00
test: voc-datalake/lambda/jobs/retention/test/test_migration_object_copies.py::test_an_erasure_of_a_deployment_item_deletes_its_objects_copies_in_the_migrating_default[author-Jane]
digest: 8648db81f3824e912849d3e77ce20c24e91b5cf4228499839578097787308c73
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: 4876bdbff
tree: baa4f181afd385e9101c7b935c30beb9b0f2d54b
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
@@ -175,7 +175,6 @@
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
_ test_an_erasure_of_a_deployment_item_deletes_its_objects_copies_in_the_migrating_default[author-Jane] _
<scratch>/voc-datalake/lambda/jobs/retention/test/test_migration_object_copies.py:111: in test_an_erasure_of_a_deployment_item_deletes_its_objects_copies_in_the_migrating_default
    assert result['deleted_objects'] == len(jane) + len(copied)
E   AssertionError: assert 3 == (3 + 3)
E    +  where 3 = len(['raw/web/2026/01/01/f1.json', 'raw/web/2026/01/01/f1/0123456789abcdef.json', 'silver/web/f1/20260101T000000000000Z-0a0b0c0d.json'])
E    +  and   3 = len(['ws/ws_01M9ZBJGSMJGKMXZ8TMDNF9JVT/raw/web/2026/01/01/f1.json', 'ws/ws_01M9ZBJGSMJGKMXZ8TMDNF9JVT/raw/web/2026/01/01/f1/0123456789abcdef.json', 'ws/ws_01M9ZBJGSMJGKMXZ8TMDNF9JVT/silver/web/f1/20260101T000000000000Z-0a0b0c0d.json'])
FAILED <scratch>/voc-datalake/lambda/jobs/retention/test/test_migration_object_copies.py::test_an_erasure_of_a_deployment_item_deletes_its_objects_copies_in_the_migrating_default[author-Jane]
============================== 1 failed in 0.51s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/retention/test/test_migration_object_copies.py::test_an_erasure_of_a_deployment_item_deletes_its_objects_copies_in_the_migrating_default[author-Jane]
============================== 1 passed in 0.44s ===============================
```

```
============================== 1 passed in 0.44s ===============================
```

```
============================== 1 passed in 0.44s ===============================
```

## Reasons

- **Tests the item.** An erasure of a deployment item deletes its objects copies in the migrating default.
- **Real path.** The real retention worker (`lambda/jobs/retention/handler.py`, its copies and the shared retention rules) driven through its handler over moto's DynamoDB and S3; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys, counts and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (the copies an item's delete removes are not counted in the run's deleted objects), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/243 on voc-lead's train 14 as 7.386.00 (at 98abe1c11, tree 4e627c84), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/244 on voc-lead's train 15 (at de1b9b9d9) as 7.386.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval3/1: train 35's frozen sha (033a5de5f) with voc-lead's landing fix staged (tree 44e0391e), taken for voc-eval (voc-lead's 13:0x ask): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree baa4f181 at 4876bdbff (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval3/1's; judged again on voc-lead's 09:11 split of train 65's records.
