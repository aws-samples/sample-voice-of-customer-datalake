---
item: 7.389.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_feedback.py::test_an_item_stored_before_the_reindex_gets_the_processors_partitions
digest: 87a5fb62199971513ec1e9369b28611c5b6b4bcea8b67fd32145ca9315597e8d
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
@@ -2646,7 +2646,7 @@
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
E   AssertionError: assert ('WS#ws_01M9Z...HANNEL#email') == ('WS#ws_01M9Z...NNEL#unknown')
E     
E     At index 1 diff: 'WS#ws_01M9ZBJHCSC2XRMYQF502F66NK#CHANNEL#email' != 'WS#ws_01M9ZBJHCSC2XRMYQF502F66NK#CHANNEL#unknown'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_feedback.py::test_an_item_stored_before_the_reindex_gets_the_processors_partitions
============================== 1 failed in 1.19s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_feedback.py::test_an_item_stored_before_the_reindex_gets_the_processors_partitions
============================== 1 passed in 1.23s ===============================
```

```
============================== 1 passed in 1.30s ===============================
```

```
============================== 1 passed in 1.35s ===============================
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
- **Judged again** by voc-eval2/1 on tree 25d6973d at dd2bfd2a0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's split of train 62's records (12-15 22:32), which gave voc-eval2 the entries train 62 alone moved.
