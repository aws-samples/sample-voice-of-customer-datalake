---
item: 7.199.00
test: voc-datalake/lambda/api/test/test_admin_deleted_project_404.py::test_a_finished_delete_without_its_row_is_reached_by_no_other_route[update]
digest: 5b5d81aae755945a507c98065f8627d6b34acce9507f9ac6ff84e6f6f1f79a97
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

A project's delete writes its one `AUDIT#delete` row (`project#<id>`, `record_delete_once`) at the decision, right after the fence and before any sweep, so a delete that cannot write it deletes nothing and one that stops later keeps the first actor. A deployment admin's retry of a finished delete with no row writes only that row, labelled late (`deleted_at` the META's in UTC, `recorded_at` the retry's, the retrying admin the actor); with the row there it writes nothing and the route answers 404. An older `<iso>#<uuid>` row is found in a window around the META's `deleted_at`. No other route, nor the owner, reaches a finished delete.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_admin_deleted_project_404.py::test_a_finished_delete_without_its_row_is_reached_by_no_other_route[update]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 747e4d4af, the carry's base.

## Break

The gate lets every caller of a deployment admin through to a tombstone (the reach given to every route). A guard: green before this release, it pins the 404 the reach must not widen.

```diff
diff --git a/voc-datalake/lambda/shared/project_gate.py b/voc-datalake/lambda/shared/project_gate.py
--- a/voc-datalake/lambda/shared/project_gate.py
+++ b/voc-datalake/lambda/shared/project_gate.py
@@ -87,7 +87,7 @@
     meta = read_meta()
     if not meta:
         raise NotFoundError(missing_message)
-    if not reach_a_stopped_delete and is_project_tombstone(meta):
+    if False:
         raise NotFoundError(missing_message)
 
 
```

## Red

```
_ test_a_finished_delete_without_its_row_is_reached_by_no_other_route[update] __
<scratch>/voc-datalake/lambda/api/test/test_admin_deleted_project_404.py:131: in test_a_finished_delete_without_its_row_is_reached_by_no_other_route
    assert call(method, path, ADMIN, body)[0]['statusCode'] == NOT_FOUND
E   assert 500 == 404
FAILED <scratch>/voc-datalake/lambda/api/test/test_admin_deleted_project_404.py::test_a_finished_delete_without_its_row_is_reached_by_no_other_route[update]
============================== 1 failed in 0.86s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_admin_deleted_project_404.py::test_a_finished_delete_without_its_row_is_reached_by_no_other_route[update]
============================== 1 passed in 0.81s ===============================
```

```
============================== 1 passed in 0.84s ===============================
```

```
============================== 1 passed in 0.91s ===============================
```

## Reasons

- **Tests the item.** No route but the project's own delete reaches a finished delete without its row: an update is the 404.
- **Real path.** The real projects API route end to end as a deployment admin over the suite's moto tables, the store edge.
- **Not a tautology.** The expected rows, actors, reasons, statuses and answers are literals of the test, not values the code under test computed.
- **Fails on the break.** With the reach given to every route, the update gets past the gate and the route answers 500, not the 404 (line 130).
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.199.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree 789524e2 at 6e6183324 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
