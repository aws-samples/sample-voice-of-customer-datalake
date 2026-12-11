---
item: 7.197.00
test: voc-datalake/lambda/api/test/test_admin_deleted_project_404.py::test_a_never_made_projects_sub_routes_answer_an_admin_the_projects_404[copy-sources]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_admin_deleted_project_404.py::test_a_never_made_projects_sub_routes_answer_an_admin_the_projects_404[copy-sources]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 747e4d4af, the carry's base.

## Break

A project with no META is no longer refused (an absent META read as an empty one).

```diff
diff --git a/voc-datalake/lambda/shared/project_gate.py b/voc-datalake/lambda/shared/project_gate.py
--- a/voc-datalake/lambda/shared/project_gate.py
+++ b/voc-datalake/lambda/shared/project_gate.py
@@ -84,9 +84,7 @@
     project's own delete still reaches a tombstone (api/projects.py ``delete_project``): a delete that began and
     stopped (status ``deleting``), whose retry finishes it, and since 7.199.00 a finished one (``deleted``), whose
     retry writes only its lost audit row, else answers the 404."""
-    meta = read_meta()
-    if not meta:
-        raise NotFoundError(missing_message)
+    meta = read_meta() or {}
     if not reach_a_stopped_delete and is_project_tombstone(meta):
         raise NotFoundError(missing_message)
 
```

## Red

```
_ test_a_never_made_projects_sub_routes_answer_an_admin_the_projects_404[copy-sources] _
<scratch>/voc-datalake/lambda/api/test/test_admin_deleted_project_404.py:63: in test_a_never_made_projects_sub_routes_answer_an_admin_the_projects_404
    assert call(method, f'/projects/p-never{rest}', ADMIN, body)[0]['statusCode'] == NOT_FOUND
E   assert 500 == 404
FAILED <scratch>/voc-datalake/lambda/api/test/test_admin_deleted_project_404.py::test_a_never_made_projects_sub_routes_answer_an_admin_the_projects_404[copy-sources]
============================== 1 failed in 0.88s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_admin_deleted_project_404.py::test_a_never_made_projects_sub_routes_answer_an_admin_the_projects_404[copy-sources]
============================== 1 passed in 1.08s ===============================
```

```
============================== 1 passed in 0.81s ===============================
```

```
============================== 1 passed in 1.00s ===============================
```

## Reasons

- **Tests the item.** A deployment admin reading a never-made project's copy sources must get the project's 404.
- **Real path.** The projects API's handler runs end to end through its access middleware and the project gate over the suite's moto table, the store edge, as a deployment admin (and an owner where the test compares them).
- **Not a tautology.** The expected statuses, bodies and counts are literals of the test, not values the code under test computed.
- **Fails on the break.** With an absent META let through, the route runs and answers 500 in this suite, not the 404 (line 62).
- **Stable.** Green 3/3 after the restore (and its file, 24 passed, before the breaks); no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.197.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree 789524e2 at 6e6183324 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
