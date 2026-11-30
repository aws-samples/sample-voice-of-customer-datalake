---
item: 7.197.00
test: voc-datalake/lambda/api/test/test_admin_deleted_project_404.py::test_a_never_made_projects_sub_routes_answer_an_admin_the_projects_404[copy-sources]
digest: ee14750060461c26cafee75ad0b4d6cc678b8d5d32b4b0625cad23cf9d73dbf2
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

A fix (P3, from a live check): a deleted or never-made project answers the deployment's admins the same 404 as everyone else on every `/projects/{id}/…` route (the projects API's middleware reads the project's META for them too); the project's own `DELETE` still reaches a delete that began and stopped, so its retry finishes it.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_admin_deleted_project_404.py::test_a_never_made_projects_sub_routes_answer_an_admin_the_projects_404[copy-sources]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 7c537f179, the carry's base.

## Break

A project with no META is no longer refused (an absent META read as an empty one).

```diff
diff --git a/voc-datalake/lambda/shared/project_gate.py b/voc-datalake/lambda/shared/project_gate.py
--- a/voc-datalake/lambda/shared/project_gate.py
+++ b/voc-datalake/lambda/shared/project_gate.py
@@ -83,9 +83,7 @@
     read once, missing or a tombstone answers ``missing_message`` as everyone's 404. ``reach_a_stopped_delete``: the
     project's own delete still reaches a project whose delete began and stopped (``deletion_started_at``, status
     ``deleting``: its retry finishes it); a finished delete (``status: deleted``) is gone for it too."""
-    meta = read_meta()
-    if not meta:
-        raise NotFoundError(missing_message)
+    meta = read_meta() or {}
     gone = meta.get('status') == PROJECT_DELETED_STATUS if reach_a_stopped_delete else is_project_tombstone(meta)
     if gone:
         raise NotFoundError(missing_message)
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_admin_deleted_project_404.py F         [100%]
voc-datalake/lambda/api/test/test_admin_deleted_project_404.py:60: in test_a_never_made_projects_sub_routes_answer_an_admin_the_projects_404
E   assert 500 == 404
FAILED voc-datalake/lambda/api/test/test_admin_deleted_project_404.py::test_a_never_made_projects_sub_routes_answer_an_admin_the_projects_404[copy-sources]
========================= 1 failed, 1 warning in 0.69s =========================
```

## Green

After `project_gate.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_admin_deleted_project_404.py .         [100%]
========================= 1 passed, 1 warning in 0.64s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_admin_deleted_project_404.py .         [100%]
========================= 1 passed, 1 warning in 0.66s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_admin_deleted_project_404.py .         [100%]
========================= 1 passed, 1 warning in 0.67s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A deployment admin reading a never-made project's copy sources must get the project's 404.
- **Real path.** The projects API's handler runs end to end through its access middleware and the project gate over the suite's moto table, the store edge, as a deployment admin (and an owner where the test compares them).
- **Not a tautology.** The expected statuses, bodies and counts are literals of the test, not values the code under test computed.
- **Fails on the break.** With an absent META let through, the route runs and answers 500 in this suite, not the 404 (line 60).
- **Stable.** Green 3/3 after the restore (and its file, 24 passed, before the breaks); no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged again** by voc-eval/100 on voc-lead's carry of 7.150.00 as 7.197.00 (tree e7556987, at 0974c6d95): the same behaviour break, on the carried projects_handler.py; the Break, Red and Green above are this run's.
- **Judged again** by voc-eval/101 on voc-lead's carry of 7.160.00 as 7.198.00 (tree 35dc5853, at 7c537f179; 7.160.00 moves the admin's existence check from the projects API's middleware into the project gate, so this test's digest moved): the same rule broken where it now lives; the Break, Red and Green above are this run's.
