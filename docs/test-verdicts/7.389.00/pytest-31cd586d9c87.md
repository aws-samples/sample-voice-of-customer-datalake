---
item: 7.389.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_feedback.py::test_an_item_stored_before_the_reindex_gets_the_processors_partitions
digest: ef6d0ea7d67b7b3942c09b107c9efb71bfc85f0172f41781c360aea0f0ba21e7
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: e25cf614918ad899bc071cee3ad20432c762d71a
tree: c3c8540fc1306be5483958bff5eed7c0f6b85998
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Slice 3h-M2h2 of the migration into default: the feedback items' copy (docs/multi-workspace.md, the row families' "Feedback items and their indexes").

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_feedback.py::test_an_item_stored_before_the_reindex_gets_the_processors_partitions
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 14's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 98abe1c11.

## Break

An item stored with no channel gets another channel's partition (email), not the processor's unknown.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -2668,7 +2668,7 @@
             raise copier.ItemRefused('feedback', INDEX_ATTRIBUTE_MISSING)
         filled[FEEDBACK_ID_INDEX_PARTITION] = feedback_id_partition(scope, feedback_id)
     if not isinstance(gsi5, str) or not gsi5.removeprefix(scope.prefix):
-        filled[CHANNEL_INDEX_PARTITION] = channel_partition(scope, str(item.get('source_channel') or UNKNOWN_CHANNEL))
+        filled[CHANNEL_INDEX_PARTITION] = channel_partition(scope, str(item.get('source_channel') or 'email'))
     return filled
 
 
```

## Red

```
____ test_an_item_stored_before_the_reindex_gets_the_processors_partitions _____
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_feedback.py:280: in test_an_item_stored_before_the_reindex_gets_the_processors_partitions
    assert (copy['gsi4pk'], copy['gsi5pk']) == (f'WS#{found.ws}#FEEDBACK#o1', f'WS#{found.ws}#CHANNEL#unknown')
E   AssertionError: assert ('WS#ws_01MA7...HANNEL#email') == ('WS#ws_01MA7...NNEL#unknown')
E     
E     At index 1 diff: 'WS#ws_01MA72RQ0TKNPTXPCY91WHNRJ7#CHANNEL#email' != 'WS#ws_01MA72RQ0TKNPTXPCY91WHNRJ7#CHANNEL#unknown'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_feedback.py::test_an_item_stored_before_the_reindex_gets_the_processors_partitions
============================== 1 failed in 2.06s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_feedback.py::test_an_item_stored_before_the_reindex_gets_the_processors_partitions
============================== 1 passed in 2.12s ===============================
```

```
============================== 1 passed in 2.19s ===============================
```

```
============================== 1 passed in 2.09s ===============================
```

## Reasons

- **Tests the item.** An item stored before the reindex gets the processors partitions.
- **Real path.** The real operator step (`scripts/workspaces/migrate_copy.py feedback`), loaded by path and run against moto's DynamoDB, KMS and S3; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys, counts and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (an item stored with no channel gets another channel's partition (email), not the processor's unknown), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/243 on voc-lead's train 14 as 7.389.00 (at 98abe1c11, tree 4e627c84), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 18 (at a2c912d05) as 7.389.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.389.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.389.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.389.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree c3c8540f at e25cf614918ad899bc071cee3ad20432c762d71a (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
