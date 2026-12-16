---
item: 7.339.00
test: voc-datalake/lambda/jobs/retention/test/test_radar_workspace_erasure.py::test_a_carried_cursor_outside_the_workspaces_review_partitions_fails[cursor4]
digest: d75eb9d0a6806c343445178a91bbddfb3c7054f272b24b1be99f837d48869dc8
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-h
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

Radar's brand claims R3a: in a workspace, a scraper, an app connector or review page, or a CSV/JSON upload may name a Radar brand only from the workspace's own brand list (`check_radar_brand`); any other key, another workspace's, the deployment's or one listed nowhere, is one 400; deployment-wide nothing is read. Also: a workspace job's carried Radar cursor with a null `sk` fails the job.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/jobs/retention/test/test_radar_workspace_erasure.py::test_a_carried_cursor_outside_the_workspaces_review_partitions_fails[cursor4]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 2's tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at dcf96b117, train 2 with its landing fixes.

## Break

A carried cursor whose `sk` is null resumes its partition's start (the base's rule) instead of failing.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/radar_walk.py b/voc-datalake/lambda/jobs/retention/radar_walk.py
--- a/voc-datalake/lambda/jobs/retention/radar_walk.py
+++ b/voc-datalake/lambda/jobs/retention/radar_walk.py
@@ -75,9 +75,9 @@
     partition = cursor.get('pk')
     if not isinstance(partition, str) or not is_workspace_review_partition(scope, partition):
         raise ValueError("a Radar cursor outside the workspace's review partitions")
-    if set(cursor) == {'pk'}:
+    sort_key = cursor.get('sk')
+    if sort_key is None:
         return partition, None
-    sort_key = cursor.get('sk')
     if not isinstance(sort_key, str) or set(cursor) != {'pk', 'sk'}:
         raise ValueError('a malformed Radar cursor')
     return partition, {'pk': partition, 'sk': sort_key}
```

## Red

```
_ test_a_carried_cursor_outside_the_workspaces_review_partitions_fails[cursor4] _
<scratch>/voc-datalake/lambda/jobs/retention/test/test_radar_workspace_erasure.py:300: in test_a_carried_cursor_outside_the_workspaces_review_partitions_fails
    with pytest.raises(ValueError, match='Radar cursor'):
         ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   Failed: DID NOT RAISE ValueError
FAILED <scratch>/voc-datalake/lambda/jobs/retention/test/test_radar_workspace_erasure.py::test_a_carried_cursor_outside_the_workspaces_review_partitions_fails[cursor4]
============================== 1 failed in 0.40s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/retention/test/test_radar_workspace_erasure.py::test_a_carried_cursor_outside_the_workspaces_review_partitions_fails[cursor4]
============================== 1 passed in 0.36s ===============================
```

```
============================== 1 passed in 0.35s ===============================
```

```
============================== 1 passed in 0.38s ===============================
```

## Reasons

- **Tests the item.** A carried cursor outside the workspaces review partitions fails.
- **Real path.** The real scrapers, integrations and manual import routes through the workspace layer (`shared/workspace_request.py`), each workspace's brand list in a moto voc-radar, and voc-retention's Radar walk; nothing of the rule under test mocked.
- **Not a tautology.** The expected statuses, answers, keys and calls are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (a carried cursor whose `sk` is null resumes its partition's start (the base's rule) instead of failing), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/232 on voc-lead's train 2 as 7.339.00 (at dcf96b117, tree 3986cfb2), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/233 on voc-lead's train (7.320.00 to 7.337.01 and its landing fixes, at 4346cfeed): a file it reads changed on the train, which moved its digest. The Break, Red and Green above are this run's, the break the earlier verdict's own, applied to the file as it is now.
- **Re-recorded** by voc-eval/234 on voc-lead's train (7.320.00 to 7.337.01 and its landing fixes, at 9b4c9ecb6): a file it reads changed on the train, which moved its digest. The Break, Red and Green above are this run's, the break the earlier verdict's own, applied to the file as it is now.
- **Re-recorded** by voc-eval/244 on voc-lead's train 15 (at de1b9b9d9) as 7.339.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 30 (at 5a86bab0d) as 7.339.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval3/1: train 35's frozen sha (033a5de5f) with voc-lead's landing fix staged (tree 44e0391e), taken for voc-eval (voc-lead's 13:0x ask): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree baa4f181 at 4876bdbff (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval3/1's; judged again on voc-lead's 09:11 split of train 65's records.
