---
item: 7.201.00
test: voc-datalake/lambda/api/test/test_project_delete_finished_race.py::test_a_retry_that_stops_after_its_fence_leaves_a_finished_delete_finished
digest: 5919af9d073871174e20c9174dfb01f9df526cdc6de3129b9775b6d33a205f87
verdict: ACCEPT
evaluator: voc-eval/77
author: voc-mp-d/author
sha: d2d85fd36
tree: 256fa0a79a9abc719c0531b6fac8cc73f4fbdd93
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
@@ -1326,7 +1326,7 @@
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
collected 1 item
voc-datalake/lambda/api/test/test_project_delete_finished_race.py F      [100%]
voc-datalake/lambda/api/test/test_project_delete_finished_race.py:72: in test_a_retry_that_stops_after_its_fence_leaves_a_finished_delete_finished
E   AssertionError: assert ('deleting', ...:00+00:00', 1) == ('deleted', '...:00+00:00', 0)
E     
E     At index 0 diff: 'deleting' != 'deleted'
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_project_delete_finished_race.py::test_a_retry_that_stops_after_its_fence_leaves_a_finished_delete_finished
========================= 1 failed, 1 warning in 0.83s =========================
```

## Green

After `projects.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_project_delete_finished_race.py .      [100%]
========================= 1 passed, 1 warning in 0.94s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_project_delete_finished_race.py .      [100%]
========================= 1 passed, 1 warning in 0.88s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_project_delete_finished_race.py .      [100%]
========================= 1 passed, 1 warning in 1.20s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A retry that read a stopped delete and stops after its fence leaves the delete another run finished meanwhile as that run left it, and never reaches its sweeps.
- **Real path.** The real `delete_project` over the suite's moto projects table, with the other run's finish put between this run's read of META and its fence; the sweeps patched only to stop or count where the test says.
- **Not a tautology.** The expected statuses, times, answers and call counts are literals of the test, not values the code under test computed.
- **Fails on the break.** With the mark taking a finished META, it is set back to `deleting` and the sweeps run (line 67).
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged again** by voc-eval/77 (the test file was reshaped for jscpd and ruff: one helper for B's finish, no assertion changed): the same break; the Red and Green above are this run's.
