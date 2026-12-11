---
item: 7.201.00
test: voc-datalake/lambda/api/test/test_project_delete_finished_race.py::test_a_retry_that_stops_after_its_fence_leaves_a_finished_delete_finished
digest: f922c99e157b75ae4fb9afb5ee50011e8e4d1049d983450e61cf446d3069bc32
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: 6e6183324
tree: 789524e2c5e9696aa921bf2064c0fa79ab2568e9
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A retry of a stopped project delete can no longer set a delete another run finished back to `deleting`: the fence's mark refuses a `deleted` META, `_start_project_deletion` then answers the finished META, and `delete_project` takes the finished delete's path with it (its row is the finishing run's, so nothing more is written or swept).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_project_delete_finished_race.py::test_a_retry_that_stops_after_its_fence_leaves_a_finished_delete_finished
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` was made equal to the author's working tree (voc-mp-m on 6b3037df5, the change unstaged; the `tree` above is that index's, since nothing was staged), on Python 3.15.2, one test file at a time. The author's tree was not edited. Recorded at d2d85fd36, the origin ancestor, as the author asked.

## Break

The fence's mark no longer refuses a finished META (its `#status <> :deleted_status` made always true).

```diff
diff --git a/voc-datalake/lambda/api/projects.py b/voc-datalake/lambda/api/projects.py
--- a/voc-datalake/lambda/api/projects.py
+++ b/voc-datalake/lambda/api/projects.py
@@ -1377,7 +1377,7 @@
                 'REMOVE gsi1pk, gsi1sk'
             ),
             ConditionExpression=('attribute_exists(pk) AND attribute_exists(sk) '
-                                 'AND (attribute_not_exists(#status) OR #status <> :deleted_status)'),
+                                 'AND (attribute_not_exists(#status) OR #status <> :deleted_status OR #status = :deleted_status)'),
             ExpressionAttributeNames={
                 '#deleting': PROJECT_DELETION_ATTRIBUTE,
                 '#status': 'status',
```

## Red

```
__ test_a_retry_that_stops_after_its_fence_leaves_a_finished_delete_finished ___
<scratch>/voc-datalake/lambda/api/test/test_project_delete_finished_race.py:73: in test_a_retry_that_stops_after_its_fence_leaves_a_finished_delete_finished
    assert (meta['status'], meta['deleted_at'], links.call_count) == ('deleted', '2026-11-20T10:05:00+00:00', 0)
E   AssertionError: assert ('deleting', ...:00+00:00', 1) == ('deleted', '...:00+00:00', 0)
E     
E     At index 0 diff: 'deleting' != 'deleted'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_project_delete_finished_race.py::test_a_retry_that_stops_after_its_fence_leaves_a_finished_delete_finished
============================== 1 failed in 0.91s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_project_delete_finished_race.py::test_a_retry_that_stops_after_its_fence_leaves_a_finished_delete_finished
============================== 1 passed in 0.84s ===============================
```

```
============================== 1 passed in 0.92s ===============================
```

```
============================== 1 passed in 0.86s ===============================
```

## Reasons

- **Tests the item.** A retry that read a stopped delete and stops after its fence leaves the delete another run finished meanwhile as that run left it, and never reaches its sweeps.
- **Real path.** The real `delete_project` over the suite's moto projects table, with the other run's finish put between this run's read of META and its fence; the sweeps patched only to stop or count where the test says.
- **Not a tautology.** The expected statuses, times, answers and call counts are literals of the test, not values the code under test computed.
- **Fails on the break.** With the mark taking a finished META, it is set back to `deleting` and the sweeps run (line 67).
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Re-recorded** by voc-eval3/1: on the train at 3a35cad73: 7.324.00 (3h-S4 part 2, a project's delete in a workspace) and its landing fixes changed this test's file or a test module it imports, so its digest moved; its assertions are unchanged. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval/232 on voc-lead's train (7.320.00 to 7.337.01 and its landing fixes, at dcf96b117): a file it reads changed on the train, which moved its digest. The Break, Red and Green above are this run's, the break the earlier verdict's own, applied to the file as it is now.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.201.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree 789524e2 at 6e6183324 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
