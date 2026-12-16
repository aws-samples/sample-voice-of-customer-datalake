---
item: 7.388.00
test: voc-datalake/lambda/jobs/retention/test/test_migration_item_copies.py::test_an_erasure_that_stays_the_deployments_reaches_defaults_copy_of_its_items[author-Jane]
digest: ae7b7bdffce6e61aef8c8b55f0905afa45c7dda5d4f0332171bfebdaed5e0f7c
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

Slice 3h-M2h1 of the migration into default: the erasure's reach to default's copies of the deployment's feedback items, built before the copy that makes them (M2h2), as 7.386.00 did for the objects.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/jobs/retention/test/test_migration_item_copies.py::test_an_erasure_that_stays_the_deployments_reaches_defaults_copy_of_its_items[author-Jane]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 14's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 98abe1c11.

## Break

The walk never hands the migrating default to the filter.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/handler.py b/voc-datalake/lambda/jobs/retention/handler.py
--- a/voc-datalake/lambda/jobs/retention/handler.py
+++ b/voc-datalake/lambda/jobs/retention/handler.py
@@ -843,7 +843,7 @@
         raise RuntimeError(f'a run that replays owed lineage only scanned {store}')
     copy = _migration_copy(walk)
     # The copy only when one migrates: a filter built for one store alone (no copy to reach) is called as it was.
-    condition = walk.filters(store) if copy is None else walk.filters(store, copy=copy)
+    condition = walk.filters(store)
     table, run = walk.tables[store], walk.run
     deleter = ItemDeleter(run, walk.s3, RAW_DATA_BUCKET, walk.tables, copy)
     retention_run = run['mode'] == MODE_RETENTION
```

## Red

```
_ test_an_erasure_that_stays_the_deployments_reaches_defaults_copy_of_its_items[author-Jane] _
<scratch>/voc-datalake/lambda/jobs/retention/test/test_migration_item_copies.py:69: in test_an_erasure_that_stays_the_deployments_reaches_defaults_copy_of_its_items
    assert (result['status'], result['deleted_items']) == ('completed', 2)
E   AssertionError: assert ('completed', 1) == ('completed', 2)
E     
E     At index 1 diff: 1 != 2
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/jobs/retention/test/test_migration_item_copies.py::test_an_erasure_that_stays_the_deployments_reaches_defaults_copy_of_its_items[author-Jane]
============================== 1 failed in 0.45s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/retention/test/test_migration_item_copies.py::test_an_erasure_that_stays_the_deployments_reaches_defaults_copy_of_its_items[author-Jane]
============================== 1 passed in 0.44s ===============================
```

```
============================== 1 passed in 0.44s ===============================
```

```
============================== 1 passed in 0.45s ===============================
```

## Reasons

- **Tests the item.** An erasure that stays the deployments reaches defaults copy of its items.
- **Real path.** The real retention worker (`lambda/jobs/retention/handler.py` and the shared retention rules) driven through its handler over moto's DynamoDB and S3; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys, counts and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (the walk never hands the migrating default to the filter), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/243 on voc-lead's train 14 as 7.388.00 (at 98abe1c11, tree 4e627c84), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.388.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval3/1: train 35's frozen sha (033a5de5f) with voc-lead's landing fix staged (tree 44e0391e), taken for voc-eval (voc-lead's 13:0x ask): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree baa4f181 at 4876bdbff (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval3/1's; judged again on voc-lead's 09:11 split of train 65's records.
