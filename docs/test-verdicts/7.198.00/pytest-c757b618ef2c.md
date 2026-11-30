---
item: 7.198.00
test: voc-datalake/lambda/api/test/test_ballots_project_access.py::test_a_tombstoned_project_reads_as_missing_for_the_deployments_admins_too
digest: 0ff340268a9817529aa2832ddd3263f61527cdf546d481728f8bb77ab6337c98
verdict: ACCEPT
evaluator: voc-eval/101
author: voc-mp-d/author
sha: 7c537f179
tree: 35dc5853f12e837a980be82eac8f4b5942b93c6e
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
@@ -123,8 +123,6 @@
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
collected 1 item
voc-datalake/lambda/api/test/test_ballots_project_access.py F            [100%]
voc-datalake/lambda/api/test/test_ballots_project_access.py:101: in test_a_tombstoned_project_reads_as_missing_for_the_deployments_admins_too
E   AssertionError: assert (200, {'succe...'open', ...}}) == (404, {'succe...en the vote'})
E     
E     At index 0 diff: 200 != 404
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_ballots_project_access.py::test_a_tombstoned_project_reads_as_missing_for_the_deployments_admins_too
========================= 1 failed, 1 warning in 0.68s =========================
```

## Green

After `project_gate.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_ballots_project_access.py .            [100%]
========================= 1 passed, 1 warning in 0.61s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_ballots_project_access.py .            [100%]
========================= 1 passed, 1 warning in 0.59s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_ballots_project_access.py .            [100%]
========================= 1 passed, 1 warning in 0.63s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A tombstoned project's ballots read as missing for the deployment's admins too.
- **Real path.** The API's routes run end to end through the gate over the suite's moto tables, the store edge, as a deployment admin.
- **Not a tautology.** The expected statuses, messages and read counts are literals of the test, not values the code under test computed.
- **Fails on the break.** With the check not made, the admin reads them (line 101).
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged again** by voc-eval/101 on voc-lead's carry of 7.160.00 as 7.198.00 (tree 35dc5853, at 7c537f179; 7.160.00 renumbered 7.198.00): the same behaviour break; the Break, Red and Green above are this run's.
