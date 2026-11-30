---
item: 7.199.00
test: voc-datalake/lambda/api/test/test_admin_deleted_project_404.py::test_an_admins_retry_of_a_finished_delete_writes_only_its_lost_row_once
digest: 9b225089479bb4d05b4f9498c4e745f8bf460a0920a2259a54c0896cf76a28a4
verdict: ACCEPT
evaluator: voc-eval/102
author: voc-mp-d/author
sha: 747e4d4af
tree: cfad9b02cbae661eae4c82d54ae160e63d4ab803
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A project's delete writes its one `AUDIT#delete` row (`project#<id>`, `record_delete_once`) at the decision, right after the fence and before any sweep, so a delete that cannot write it deletes nothing and one that stops later keeps the first actor. A deployment admin's retry of a finished delete with no row writes only that row, labelled late (`deleted_at` the META's in UTC, `recorded_at` the retry's, the retrying admin the actor); with the row there it writes nothing and the route answers 404. An older `<iso>#<uuid>` row is found in a window around the META's `deleted_at`. No other route, nor the owner, reaches a finished delete.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_admin_deleted_project_404.py::test_an_admins_retry_of_a_finished_delete_writes_only_its_lost_row_once
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 747e4d4af, the carry's base.

## Break

The route answers a retry that wrote nothing with 200, not the project's 404.

```diff
diff --git a/voc-datalake/lambda/api/projects_handler.py b/voc-datalake/lambda/api/projects_handler.py
--- a/voc-datalake/lambda/api/projects_handler.py
+++ b/voc-datalake/lambda/api/projects_handler.py
@@ -895,7 +895,7 @@
 @tracer.capture_method
 def api_delete_project(project_id: str):
     result = delete_project(project_id, actor=_delete_actor())
-    if result.get('recorded') is False:
+    if False:
         # A finished delete whose audit row is there: nothing was written, and the project is gone (7.199.00).
         raise NotFoundError(project_gate.PROJECT_NOT_FOUND)
     # Its rows stay in the prioritization partition; their open room votes must not
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_admin_deleted_project_404.py F         [100%]
voc-datalake/lambda/api/test/test_admin_deleted_project_404.py:99: in test_an_admins_retry_of_a_finished_delete_writes_only_its_lost_row_once
E   assert 200 == 404
FAILED voc-datalake/lambda/api/test/test_admin_deleted_project_404.py::test_an_admins_retry_of_a_finished_delete_writes_only_its_lost_row_once
========================= 1 failed, 1 warning in 0.69s =========================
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
========================= 1 passed, 1 warning in 0.65s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_admin_deleted_project_404.py .         [100%]
========================= 1 passed, 1 warning in 0.66s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Through the route: the first retry writes the lost row only, and a second one writes nothing and is the 404.
- **Real path.** The real projects API route end to end as a deployment admin over the suite's moto tables, the store edge.
- **Not a tautology.** The expected rows, actors, reasons, statuses and answers are literals of the test, not values the code under test computed.
- **Fails on the break.** With the 404 gone, the second retry answers 200 (line 99).
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged again** by voc-eval/102 on voc-lead's carry of 7.163.00 as 7.199.00 (tree cfad9b02, at 747e4d4af; this release moved the test's digest, or carried it): the same behaviour break; the Break, Red and Green above are this run's.
