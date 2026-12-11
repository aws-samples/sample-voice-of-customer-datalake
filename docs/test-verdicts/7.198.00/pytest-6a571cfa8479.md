---
item: 7.198.00
test: voc-datalake/lambda/api/test/test_ballots_project_access.py::test_an_admin_still_reads_and_closes_a_deleted_projects_vote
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_ballots_project_access.py::test_an_admin_still_reads_and_closes_a_deleted_projects_vote
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 7c537f179, the carry's base.

## Break

Closing a deleted project's vote loses its clean-up pass (`for_cleanup=False`). (Refitted at train 47's (A), 688a5a0a4: The call now passes scope= instead of workspace=; for_cleanup=True becomes False as before (reflowed so the statement's first line changes).)

```diff
--- a/voc-datalake/lambda/api/ballots_handler.py
+++ b/voc-datalake/lambda/api/ballots_handler.py
@@ -607,2 +607,2 @@
-    _require_project_level(_session_project_id(item, workspace=scope.workspace), level, 'Voting session not found',
-                           scope=scope, for_cleanup=True)
+    _require_project_level(_session_project_id(item, workspace=scope.workspace), level, 'Voting session not found', scope=scope,
+                           for_cleanup=False)
```

## Red

```
_________ test_an_admin_still_reads_and_closes_a_deleted_projects_vote _________
<scratch>/voc-datalake/lambda/api/test/test_ballots_project_access.py:334: in test_an_admin_still_reads_and_closes_a_deleted_projects_vote
    assert _facilitator(tables, 'GET', path, ADMIN)[0] == 200
E   assert 404 == 200
FAILED <scratch>/voc-datalake/lambda/api/test/test_ballots_project_access.py::test_an_admin_still_reads_and_closes_a_deleted_projects_vote
============================== 1 failed in 0.70s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_ballots_project_access.py::test_an_admin_still_reads_and_closes_a_deleted_projects_vote
============================== 1 passed in 0.68s ===============================
```

```
============================== 1 passed in 0.67s ===============================
```

```
============================== 1 passed in 0.69s ===============================
```

## Reasons

- **Tests the item.** A deployment admin must still read and close a deleted project's vote. A guard: green before this release (there was no check then), it pins the pass this release keeps.
- **Real path.** The API's routes run end to end through the gate over the suite's moto tables, the store edge, as a deployment admin.
- **Not a tautology.** The expected statuses, messages and read counts are literals of the test, not values the code under test computed.
- **Fails on the break.** With the clean-up pass gone, the close is refused (line 334).
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.198.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
