---
item: 7.198.00
test: voc-datalake/lambda/api/test/test_projects_prioritization_ballots.py::TestOnlyAnAdminDeletesARow::test_an_admin_still_deletes_a_row_whose_project_is_gone
digest: 01989744e2ea8bd42c45afca60143c80416afe219f154df068530eaf54693d4c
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_projects_prioritization_ballots.py::TestOnlyAnAdminDeletesARow::test_an_admin_still_deletes_a_row_whose_project_is_gone
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 7c537f179, the carry's base.

## Break

A board row's delete loses its clean-up pass (`_require_row_project_edit(..., for_cleanup=False)`).

```diff
diff --git a/voc-datalake/lambda/api/projects_handler.py b/voc-datalake/lambda/api/projects_handler.py
--- a/voc-datalake/lambda/api/projects_handler.py
+++ b/voc-datalake/lambda/api/projects_handler.py
@@ -4112,7 +4112,7 @@
     # private projects' rows. A deleted project's row is still the admin's to delete (for_cleanup, 7.198.00).
     row_project = row.get('project_id')
     if isinstance(row_project, str) and row_project:
-        _require_row_project_edit(row_project, for_cleanup=True)
+        _require_row_project_edit(row_project, for_cleanup=False)
 
     # Only a DEFAULT row needs a sibling, and only a default row pays the query that
     # looks for one: a row somebody composed is never the reason a project has a row
```

## Red

```
E   AssertionError: assert (500, ['ROW#r...#user:alice']) == (200, [], [])
E     
E     At index 0 diff: 500 != 200
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_projects_prioritization_ballots.py::TestOnlyAnAdminDeletesARow::test_an_admin_still_deletes_a_row_whose_project_is_gone
============================== 1 failed in 0.94s ===============================
```

(The assertion lines first above are from a rerun of the same break with `--tb=short`, the excerpt having left them out: red at the test's own assert.)

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_projects_prioritization_ballots.py::TestOnlyAnAdminDeletesARow::test_an_admin_still_deletes_a_row_whose_project_is_gone
============================== 1 passed in 0.62s ===============================
```

```
============================== 1 passed in 0.59s ===============================
```

```
============================== 1 passed in 0.61s ===============================
```

## Reasons

- **Tests the item.** A deployment admin must still delete a board row whose project is gone.
- **Real path.** The API's routes run end to end through the gate over the suite's moto tables, the store edge, as a deployment admin.
- **Not a tautology.** The expected statuses, messages and read counts are literals of the test, not values the code under test computed.
- **Fails on the break.** With the clean-up pass gone, the delete is refused (line 5599).
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.198.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
