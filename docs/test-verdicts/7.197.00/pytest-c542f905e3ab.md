---
item: 7.197.00
test: voc-datalake/lambda/api/test/test_admin_deleted_project_404.py::test_a_never_made_projects_sub_routes_answer_an_admin_the_projects_404[copy-sources]
digest: f0de1a76976fba2ee11527ac438949924ca29a3bd596b4b5afa6f6cd99677d42
verdict: ACCEPT
evaluator: voc-eval/100
author: voc-mp-d/author
sha: 0974c6d95
tree: e7556987e5796f36dab32cd004871ff7c39cfc00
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

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 0974c6d95, the carry's base.

## Break

A project with no META is no longer refused (an absent META read as an empty one).

```diff
diff --git a/voc-datalake/lambda/api/projects_handler.py b/voc-datalake/lambda/api/projects_handler.py
--- a/voc-datalake/lambda/api/projects_handler.py
+++ b/voc-datalake/lambda/api/projects_handler.py
@@ -256,9 +256,7 @@
     delete began and stopped (its tombstone carries ``deletion_started_at``; the retry finishes it: api/projects.py
     ``delete_project``); a finished delete (``status: deleted``) is gone for it too.
     """
-    meta = _gate_meta(project_id, workspace)
-    if not meta:
-        raise NotFoundError(project_gate.PROJECT_NOT_FOUND)
+    meta = _gate_meta(project_id, workspace) or {}
     gone = meta.get('status') == PROJECT_DELETED_STATUS if finishing_a_delete else is_project_tombstone(meta)
     if gone:
         raise NotFoundError(project_gate.PROJECT_NOT_FOUND)
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_admin_deleted_project_404.py F         [100%]
voc-datalake/lambda/api/test/test_admin_deleted_project_404.py:60: in test_a_never_made_projects_sub_routes_answer_an_admin_the_projects_404
E   assert 500 == 404
FAILED voc-datalake/lambda/api/test/test_admin_deleted_project_404.py::test_a_never_made_projects_sub_routes_answer_an_admin_the_projects_404[copy-sources]
========================= 1 failed, 1 warning in 0.72s =========================
```

## Green

After `projects_handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_admin_deleted_project_404.py .         [100%]
========================= 1 passed, 1 warning in 0.66s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_admin_deleted_project_404.py .         [100%]
========================= 1 passed, 1 warning in 0.62s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_admin_deleted_project_404.py .         [100%]
========================= 1 passed, 1 warning in 0.65s =========================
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
