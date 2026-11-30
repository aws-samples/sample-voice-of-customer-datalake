---
item: 7.198.00
test: voc-datalake/lambda/api/test/test_ballots_project_access.py::test_an_admin_still_reads_and_closes_a_deleted_projects_vote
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_ballots_project_access.py::test_an_admin_still_reads_and_closes_a_deleted_projects_vote
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 7c537f179, the carry's base.

## Break

Closing a deleted project's vote loses its clean-up pass (`for_cleanup=False`).

```diff
diff --git a/voc-datalake/lambda/api/ballots_handler.py b/voc-datalake/lambda/api/ballots_handler.py
--- a/voc-datalake/lambda/api/ballots_handler.py
+++ b/voc-datalake/lambda/api/ballots_handler.py
@@ -593,7 +593,7 @@
     require_deployment(workspace, BALLOT_ROWS_STORE)
     # Both callers (a vote's status read and its close) are the delete's clean-up: an admin keeps the pass (7.198.00).
     _require_project_level(_session_project_id(item, workspace=workspace), level, 'Voting session not found',
-                           workspace=workspace, for_cleanup=True)
+                           workspace=workspace, for_cleanup=False)
 
 
 def _project_gone(project_id: Any, *, workspace: 'WorkspaceScope | None') -> bool:
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_ballots_project_access.py F            [100%]
voc-datalake/lambda/api/test/test_ballots_project_access.py:334: in test_an_admin_still_reads_and_closes_a_deleted_projects_vote
E   assert 404 == 200
FAILED voc-datalake/lambda/api/test/test_ballots_project_access.py::test_an_admin_still_reads_and_closes_a_deleted_projects_vote
========================= 1 failed, 1 warning in 0.64s =========================
```

## Green

After `ballots_handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_ballots_project_access.py .            [100%]
========================= 1 passed, 1 warning in 0.61s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_ballots_project_access.py .            [100%]
========================= 1 passed, 1 warning in 0.61s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_ballots_project_access.py .            [100%]
========================= 1 passed, 1 warning in 0.64s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A deployment admin must still read and close a deleted project's vote. A guard: green before this release (there was no check then), it pins the pass this release keeps.
- **Real path.** The API's routes run end to end through the gate over the suite's moto tables, the store edge, as a deployment admin.
- **Not a tautology.** The expected statuses, messages and read counts are literals of the test, not values the code under test computed.
- **Fails on the break.** With the clean-up pass gone, the close is refused (line 334).
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged again** by voc-eval/101 on voc-lead's carry of 7.160.00 as 7.198.00 (tree 35dc5853, at 7c537f179; 7.160.00 renumbered 7.198.00): the same behaviour break; the Break, Red and Green above are this run's.
