---
item: 7.198.00
test: voc-datalake/lambda/api/test/test_ballots_project_access.py::test_a_tombstoned_project_reads_as_missing_for_the_deployments_admins_too
digest: 8d7e05b3771581de14fcb0e378e668d59a3ceb19a77756629ec52ebdb80efa01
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_ballots_project_access.py::test_a_tombstoned_project_reads_as_missing_for_the_deployments_admins_too
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 7c537f179, the carry's base.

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
__ test_a_tombstoned_project_reads_as_missing_for_the_deployments_admins_too ___
<scratch>/voc-datalake/lambda/api/test/test_ballots_project_access.py:101: in test_a_tombstoned_project_reads_as_missing_for_the_deployments_admins_too
    assert (status, admin_body) == (404, missing_body)
E   AssertionError: assert (200, {'succe...'open', ...}}) == (404, {'succe...en the vote'})
E     
E     At index 0 diff: 200 != 404
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_ballots_project_access.py::test_a_tombstoned_project_reads_as_missing_for_the_deployments_admins_too
============================== 1 failed in 0.83s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_ballots_project_access.py::test_a_tombstoned_project_reads_as_missing_for_the_deployments_admins_too
============================== 1 passed in 0.80s ===============================
```

```
============================== 1 passed in 0.96s ===============================
```

```
============================== 1 passed in 0.78s ===============================
```

## Reasons

- **Tests the item.** A tombstoned project's ballots read as missing for the deployment's admins too.
- **Real path.** The API's routes run end to end through the gate over the suite's moto tables, the store edge, as a deployment admin.
- **Not a tautology.** The expected statuses, messages and read counts are literals of the test, not values the code under test computed.
- **Fails on the break.** With the check not made, the admin reads them (line 101).
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.198.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
