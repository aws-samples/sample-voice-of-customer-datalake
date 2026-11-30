---
item: 7.198.00
test: voc-datalake/lambda/api/test/test_projects_prioritization_ballots.py::TestOnlyAnAdminDeletesARow::test_an_admin_still_deletes_a_row_whose_project_is_gone
digest: f96b1c49ffdab1aa0ae759a6b6b339fbacc1b9ffe824722908ae9e53a2207fd9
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_projects_prioritization_ballots.py::TestOnlyAnAdminDeletesARow::test_an_admin_still_deletes_a_row_whose_project_is_gone
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 7c537f179, the carry's base.

## Break

A board row's delete loses its clean-up pass (`_require_row_project_edit(..., for_cleanup=False)`).

```diff
diff --git a/voc-datalake/lambda/api/projects_handler.py b/voc-datalake/lambda/api/projects_handler.py
--- a/voc-datalake/lambda/api/projects_handler.py
+++ b/voc-datalake/lambda/api/projects_handler.py
@@ -3972,7 +3972,7 @@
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
collected 1 item
voc-datalake/lambda/api/test/test_projects_prioritization_ballots.py F   [100%]
voc-datalake/lambda/api/test/test_projects_prioritization_ballots.py:5599: in test_an_admin_still_deletes_a_row_whose_project_is_gone
E   AssertionError: assert (500, ['ROW#r...#user:alice']) == (200, [], [])
E     
E     At index 0 diff: 500 != 200
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_projects_prioritization_ballots.py::TestOnlyAnAdminDeletesARow::test_an_admin_still_deletes_a_row_whose_project_is_gone
========================= 1 failed, 1 warning in 0.81s =========================
```

## Green

After `projects_handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_projects_prioritization_ballots.py .   [100%]
========================= 1 passed, 1 warning in 0.57s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_projects_prioritization_ballots.py .   [100%]
========================= 1 passed, 1 warning in 0.63s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_projects_prioritization_ballots.py .   [100%]
========================= 1 passed, 1 warning in 0.76s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A deployment admin must still delete a board row whose project is gone.
- **Real path.** The API's routes run end to end through the gate over the suite's moto tables, the store edge, as a deployment admin.
- **Not a tautology.** The expected statuses, messages and read counts are literals of the test, not values the code under test computed.
- **Fails on the break.** With the clean-up pass gone, the delete is refused (line 5599).
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged again** by voc-eval/51 after the author reshaped this case for jscpd (it deletes the one row and checks the status, the rows and the ballots together, with the real gate check): the same break, and the Red and Green above are this run's.
- **Judged again** by voc-eval/101 on voc-lead's carry of 7.160.00 as 7.198.00 (tree 35dc5853, at 7c537f179; 7.160.00 renumbered 7.198.00): the same behaviour break; the Break, Red and Green above are this run's.
