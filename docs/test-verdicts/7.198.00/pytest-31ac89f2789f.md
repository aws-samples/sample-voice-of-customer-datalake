---
item: 7.198.00
test: voc-datalake/lambda/api/test/test_library_routes.py::test_an_admins_link_to_a_deleted_project_is_refused_as_for_anyone
digest: 71711fc7c21f434ecddc911d0fd240035c202deccad3e4a183ddf4e5979debfb
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: 688a5a0a4
tree: a543effef35e2650fe5631fe1cc747d900fbf677
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The cause-level fix: the project gate (shared/project_gate.py `require_project_level`) reads a project's META for a deployment admin too, so a missing or deleted project is everyone's 404 on every gated route, not only the projects API's; the project's own delete still reaches a delete that began and stopped, and the clean-up routes (closing a deleted project's vote, deleting a board row whose project is gone) keep the admin's pass without a read.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_library_routes.py::test_an_admins_link_to_a_deleted_project_is_refused_as_for_anyone
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 1a008d39b, the carry's base.

## Break

The gate no longer checks a deployment admin's project (`_require_live_for_admin` not called).

```diff
diff --git a/voc-datalake/lambda/shared/project_gate.py b/voc-datalake/lambda/shared/project_gate.py
--- a/voc-datalake/lambda/shared/project_gate.py
+++ b/voc-datalake/lambda/shared/project_gate.py
@@ -129,8 +129,6 @@
     project_access.require_membership(caller, workspace=workspace, membership=membership)
     if membership is None:
         if caller.is_admin:
-            if not for_cleanup:
-                _require_live_for_admin(read_meta, missing_message, reach_a_stopped_delete=reach_a_stopped_delete)
             return ProjectAccess(role=project_access.ROLE_ADMIN)
     elif not project_access.workspace_admits(caller, membership):
         raise NotFoundError(missing_message)
```

## Red

```
______ test_an_admins_link_to_a_deleted_project_is_refused_as_for_anyone _______
<scratch>/voc-datalake/lambda/api/test/test_library_routes.py:340: in test_an_admins_link_to_a_deleted_project_is_refused_as_for_anyone
    assert status == 404
E   assert 201 == 404
FAILED <scratch>/voc-datalake/lambda/api/test/test_library_routes.py::test_an_admins_link_to_a_deleted_project_is_refused_as_for_anyone
============================== 1 failed in 0.97s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_library_routes.py::test_an_admins_link_to_a_deleted_project_is_refused_as_for_anyone
============================== 1 passed in 0.87s ===============================
```

```
============================== 1 passed in 0.88s ===============================
```

```
============================== 1 passed in 0.87s ===============================
```

## Reasons

- **Tests the item.** A deployment admin's link of a library item to a deleted project must be refused, as anyone's.
- **Real path.** The API's routes run end to end through the gate over the suite's moto tables, the store edge, as a deployment admin.
- **Not a tautology.** The expected statuses, messages and read counts are literals of the test, not values the code under test computed.
- **Fails on the break.** With the check not made, the admin's link is made (line 340).
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Re-recorded** by voc-eval/125 on voc-lead's carry of voc-mp-c's 27aef2922 as 7.219.00 (tree 27b6773b, at f3f39985c): its file now passes `workspace=None` explicitly to the library's keys, which moved its digest; this test's assertions are unchanged. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/131 on voc-lead's carry of voc-mp-c's c99f939c7 as 7.224.00 (tree cd4962a6, at 1a008d39b): its file or one it imports changed (S1c-b's calls name `workspace`), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/131 after voc-lead's two landing fixes on 7.224.00 (tree bfb0f5c0, at 1a008d39b: a shared store stub in memory_fixtures.py, and agents_store's write_last_run_status with the guard's counts moved), which moved its digest. The Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.198.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
