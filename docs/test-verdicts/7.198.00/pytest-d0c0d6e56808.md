---
item: 7.198.00
test: voc-datalake/lambda/shared/test/test_project_gate.py::TestRequireProjectLevel::test_the_projects_own_delete_reaches_a_stopped_delete_never_a_finished_one
digest: b2397c9670def7c0eabe0ecafb01e19cbfbc97734d6976cf7ed46d8ae5701b95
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_project_gate.py::TestRequireProjectLevel::test_the_projects_own_delete_reaches_a_stopped_delete_never_a_finished_one
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 7c537f179, the carry's base.

## Break

A finished delete (`status: deleted`) is no longer gone for the project's own delete.

```diff
diff --git a/voc-datalake/lambda/shared/project_gate.py b/voc-datalake/lambda/shared/project_gate.py
--- a/voc-datalake/lambda/shared/project_gate.py
+++ b/voc-datalake/lambda/shared/project_gate.py
@@ -86,7 +86,7 @@
     meta = read_meta()
     if not meta:
         raise NotFoundError(missing_message)
-    gone = meta.get('status') == PROJECT_DELETED_STATUS if reach_a_stopped_delete else is_project_tombstone(meta)
+    gone = False if reach_a_stopped_delete else is_project_tombstone(meta)
     if gone:
         raise NotFoundError(missing_message)
 
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_project_gate.py F                   [100%]
voc-datalake/lambda/shared/test/test_project_gate.py:143: in test_the_projects_own_delete_reaches_a_stopped_delete_never_a_finished_one
E   Failed: DID NOT RAISE NotFoundError
FAILED voc-datalake/lambda/shared/test/test_project_gate.py::TestRequireProjectLevel::test_the_projects_own_delete_reaches_a_stopped_delete_never_a_finished_one
========================= 1 failed, 1 warning in 0.33s =========================
```

## Green

After `project_gate.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_project_gate.py .                   [100%]
========================= 1 passed, 1 warning in 0.30s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_project_gate.py .                   [100%]
========================= 1 passed, 1 warning in 0.29s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_project_gate.py .                   [100%]
========================= 1 passed, 1 warning in 0.30s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The project's own delete must still reach a project whose delete began and stopped, so its retry finishes it, and never one whose delete finished.
- **Real path.** The real gate function over a recording META reader, as its routes call it.
- **Not a tautology.** The expected statuses, messages and read counts are literals of the test, not values the code under test computed.
- **Fails on the break.** With a finished delete reached, the second call does not raise the 404 (line 143).
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- (voc-eval/51) Recorded on this break rather than on the stopped delete refused: refused, the gate raises inside the test's first call, before its assertion, which does not count.
- **Judged again** by voc-eval/101 on voc-lead's carry of 7.160.00 as 7.198.00 (tree 35dc5853, at 7c537f179; 7.160.00 renumbered 7.198.00): the same behaviour break; the Break, Red and Green above are this run's.
