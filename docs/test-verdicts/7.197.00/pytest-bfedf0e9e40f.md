---
item: 7.197.00
test: voc-datalake/lambda/api/test/test_admin_deleted_project_404.py::test_a_finished_delete_answers_the_admin_404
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

A fix (P3, from a live check): a deleted or never-made project answers the deployment's admins the same 404 as everyone else on every `/projects/{id}/…` route (the projects API's middleware reads the project's META for them too); the project's own `DELETE` still reaches a delete that began and stopped, so its retry finishes it.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_admin_deleted_project_404.py::test_a_finished_delete_answers_the_admin_404
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 747e4d4af, the carry's base.

## Break

The route answers a finished delete's retry that wrote nothing with 200, not the project's 404 (7.163.00 moved the 404 there: the gate now lets the project's own delete reach a finished one, so the earlier break, in the gate's `gone` line, no longer exists). (Refitted at train 47's (A), 688a5a0a4: the same changed lines, the context lines around them that later carries reworded left out.)

```diff
--- a/voc-datalake/lambda/api/projects_handler.py
+++ b/voc-datalake/lambda/api/projects_handler.py
@@ -1008,1 +1008,1 @@
-    if result.get('recorded') is False:
+    if False:
```

## Red

```
_________________ test_a_finished_delete_answers_the_admin_404 _________________
<scratch>/voc-datalake/lambda/api/test/test_admin_deleted_project_404.py:114: in test_a_finished_delete_answers_the_admin_404
    assert call('DELETE', '/projects/p1', ADMIN)[0]['statusCode'] == NOT_FOUND
E   assert 200 == 404
FAILED <scratch>/voc-datalake/lambda/api/test/test_admin_deleted_project_404.py::test_a_finished_delete_answers_the_admin_404
============================== 1 failed in 0.88s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_admin_deleted_project_404.py::test_a_finished_delete_answers_the_admin_404
============================== 1 passed in 1.06s ===============================
```

```
============================== 1 passed in 1.05s ===============================
```

```
============================== 1 passed in 0.82s ===============================
```

## Reasons

- **Tests the item.** A deployment admin's `DELETE` of a project whose delete finished must answer the project's 404.
- **Real path.** The projects API's handler runs end to end through its access middleware and the project gate over the suite's moto table, the store edge, as a deployment admin (and an owner where the test compares them).
- **Not a tautology.** The expected statuses, bodies and counts are literals of the test, not values the code under test computed.
- **Fails on the break.** With a finished delete not treated as gone, the delete runs again and answers 500, not the 404 (line 113).
- **Stable.** Green 3/3 after the restore (and its file, 24 passed, before the breaks); no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.197.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree 789524e2 at 6e6183324 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
