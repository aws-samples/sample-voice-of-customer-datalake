---
item: 7.195.00
test: voc-datalake/lambda/shared/test/test_feedback_workspace.py::test_each_partition_of_a_workspaces_request_is_its_own
digest: 44aefbd586b30cbd8fc21e4342eb9a462edb38461ee122c67f68d6a20e645485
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

The three feedback assists (PR/FAQ autofill, a document's brief, research questions) take their workspace (3h-S8 part 2), behind the projects seam: with `RESOLVE` on, a member's assist starts its job in their workspace, reads that workspace's project, feedback (its date, category and channel partitions), labels and product context, carries their category scope, and completes in the worker in that workspace. With the seam off, as in every deployment until the flip, everything is the deployment's as before.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_feedback_workspace.py::test_each_partition_of_a_workspaces_request_is_its_own
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` was made equal to the author's working tree (voc-mp-i on 49ecf97df, the change unstaged and frozen; the `tree` above is that index's, since nothing was staged), on Python 3.15.2. The author's tree was not edited. Recorded at 6f8c7adfb (origin, an ancestor of the author's HEAD), as the author asked.

## Break

The category partition is the deployment's (`CATEGORY#…`) whatever the request's workspace.

```diff
diff --git a/voc-datalake/lambda/shared/feedback.py b/voc-datalake/lambda/shared/feedback.py
--- a/voc-datalake/lambda/shared/feedback.py
+++ b/voc-datalake/lambda/shared/feedback.py
@@ -504,7 +504,7 @@
         if self.by_category:
             for category in self.categories:
                 yield Partition(FEEDBACK_BY_CATEGORY_INDEX,
-                                Key('gsi2pk').eq(category_partition(self.workspace, category)))
+                                Key('gsi2pk').eq(f'CATEGORY#{category}'))
             return
         today = datetime.now(UTC)
         for i in range(self.days):
```

## Red

```
____________ test_each_partition_of_a_workspaces_request_is_its_own ____________
<scratch>/voc-datalake/lambda/shared/test/test_feedback_workspace.py:58: in test_each_partition_of_a_workspaces_request_is_its_own
    assert keys == [f'WS#{A.ws}#CATEGORY#delivery']
E   AssertionError: assert ['CATEGORY#delivery'] == ['WS#ws_01JC3...ORY#delivery']
E     
E     At index 0 diff: 'CATEGORY#delivery' != 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#CATEGORY#delivery'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_feedback_workspace.py::test_each_partition_of_a_workspaces_request_is_its_own
============================== 1 failed in 1.16s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_feedback_workspace.py::test_each_partition_of_a_workspaces_request_is_its_own
============================== 1 passed in 1.16s ===============================
```

```
============================== 1 passed in 1.17s ===============================
```

```
============================== 1 passed in 1.19s ===============================
```

## Reasons

- **Tests the item.** Each partition a workspace's request names (date, category, channel) must be that workspace's.
- **Real path.** The real feedback readers (`shared/feedback.py`, `shared/feedback_sampling.py`) over a moto table holding the deployment's and a workspace's rows of the same dates, categories and channels.
- **Not a tautology.** The expected statuses, keys and texts are literals of the test or rows read back from the tables, not values the code under test computed.
- **Fails on the break.** With the deployment's category partition, the request names it (line 58).
- **Stable.** Green 3/3 after the restore (and the two files, 41 passed, before the breaks); no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.195.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree c3c8540f at e25cf614918ad899bc071cee3ad20432c762d71a (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
