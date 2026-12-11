---
item: 7.199.00
test: voc-datalake/lambda/api/test/test_admin_deleted_project_404.py::test_an_admins_retry_of_a_finished_delete_writes_only_its_lost_row_once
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_admin_deleted_project_404.py::test_an_admins_retry_of_a_finished_delete_writes_only_its_lost_row_once
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 747e4d4af, the carry's base.

## Break

The route answers a retry that wrote nothing with 200, not the project's 404. (Refitted at train 47's (A), 688a5a0a4: the same changed lines, the context lines around them that later carries reworded left out.)

```diff
--- a/voc-datalake/lambda/api/projects_handler.py
+++ b/voc-datalake/lambda/api/projects_handler.py
@@ -1008,1 +1008,1 @@
-    if result.get('recorded') is False:
+    if False:
```

## Red

```
___ test_an_admins_retry_of_a_finished_delete_writes_only_its_lost_row_once ____
<scratch>/voc-datalake/lambda/api/test/test_admin_deleted_project_404.py:100: in test_an_admins_retry_of_a_finished_delete_writes_only_its_lost_row_once
    assert call('DELETE', '/projects/p1', ADMIN)[0]['statusCode'] == NOT_FOUND
E   assert 200 == 404
FAILED <scratch>/voc-datalake/lambda/api/test/test_admin_deleted_project_404.py::test_an_admins_retry_of_a_finished_delete_writes_only_its_lost_row_once
============================== 1 failed in 1.19s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_admin_deleted_project_404.py::test_an_admins_retry_of_a_finished_delete_writes_only_its_lost_row_once
============================== 1 passed in 1.06s ===============================
```

```
============================== 1 passed in 1.11s ===============================
```

```
============================== 1 passed in 0.85s ===============================
```

## Reasons

- **Tests the item.** Through the route: the first retry writes the lost row only, and a second one writes nothing and is the 404.
- **Real path.** The real projects API route end to end as a deployment admin over the suite's moto tables, the store edge.
- **Not a tautology.** The expected rows, actors, reasons, statuses and answers are literals of the test, not values the code under test computed.
- **Fails on the break.** With the 404 gone, the second retry answers 200 (line 99).
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.199.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree 789524e2 at 6e6183324 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
