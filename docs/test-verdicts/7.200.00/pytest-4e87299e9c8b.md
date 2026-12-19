---
item: 7.200.00
test: voc-datalake/lambda/shared/test/test_sweep_deleted_project_reviews_script.py::test_the_fence_is_a_finished_delete_with_its_time
digest: e7f64f4718fd38e67370105c02fd2ea82f8b7b107c027438fe4617f489085177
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

A project's delete takes its documents' comment threads with it (TENETS.md D5, the owner's answer): after its review links, each series the project's documents name or the deployment's series registry lists is recorded once (`AUDIT#delete` kind `comment_series`, its ids and `threads_deleted`, no content), its comment partition deleted, then its registry row last. A deployment thread is put only in a transaction that checks the project has no delete begun, so no thread outlives its registry row (a conflict is tried again, up to 3 times). A one-off script sweeps what projects deleted before left: dry run by default, `--apply` in the delete's order, a project with no META fenced first and only with `--include-missing-meta`, every removal recorded once.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_sweep_deleted_project_reviews_script.py::test_the_fence_is_a_finished_delete_with_its_time
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at b77f0f3fa, the carry's base.

## Break

The fence's META is written with a `deleted_at` that is not its time.

```diff
diff --git a/voc-datalake/scripts/projects/sweep_deleted_project_reviews.py b/voc-datalake/scripts/projects/sweep_deleted_project_reviews.py
--- a/voc-datalake/scripts/projects/sweep_deleted_project_reviews.py
+++ b/voc-datalake/scripts/projects/sweep_deleted_project_reviews.py
@@ -166,7 +166,7 @@
     at = now_iso()
     try:
         table.put_item(Item={**project_meta_key(project_id, workspace=None), 'project_id': project_id,
-                             PROJECT_DELETION_ATTRIBUTE: at, 'deleted_at': at, 'status': PROJECT_DELETED_STATUS,
+                             PROJECT_DELETION_ATTRIBUTE: at, 'deleted_at': 'unknown', 'status': PROJECT_DELETED_STATUS,
                              'swept_reason': SWEEP_REASON},
                        ConditionExpression='attribute_not_exists(pk)')
     except ClientError as error:
```

## Red

```
______________ test_the_fence_is_a_finished_delete_with_its_time _______________
<scratch>/voc-datalake/lambda/shared/test/test_sweep_deleted_project_reviews_script.py:161: in test_the_fence_is_a_finished_delete_with_its_time
    assert (meta['status'], meta['deleted_at'] == meta['deletion_started_at']) == ('deleted', True)
E   AssertionError: assert ('deleted', False) == ('deleted', True)
E     
E     At index 1 diff: False != True
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_sweep_deleted_project_reviews_script.py::test_the_fence_is_a_finished_delete_with_its_time
============================== 1 failed in 1.60s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_sweep_deleted_project_reviews_script.py::test_the_fence_is_a_finished_delete_with_its_time
============================== 1 passed in 1.55s ===============================
```

```
============================== 1 passed in 1.59s ===============================
```

```
============================== 1 passed in 1.56s ===============================
```

## Reasons

- **Tests the item.** The fence is a finished delete with its time (`deleted_at` equal to `deletion_started_at`) and its audit row.
- **Real path.** The real sweep script, loaded from its path, over a moto voc-projects table, the store edge.
- **Not a tautology.** The expected rows, counts, records and lines are literals of the test, not values the code under test computed.
- **Fails on the break.** With a `deleted_at` that is not its time, the comparison fails (line 161).
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.200.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree c3c8540f at e25cf614918ad899bc071cee3ad20432c762d71a (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
