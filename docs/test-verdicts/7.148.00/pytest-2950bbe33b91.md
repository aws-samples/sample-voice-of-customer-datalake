---
item: 7.148.00
test: voc-datalake/lambda/api/test/test_project_delete_review_links.py::test_every_reviewer_route_answers_the_link_gone_404_once_the_project_is_deleted[reply]
digest: 662a14924cbfd2c0e1a6da64232d9b71ade9fa836c6d650555623543f9d2c8ce
verdict: ACCEPT
evaluator: voc-eval/39
author: voc-mp-d/author
sha: d2d85fd36
tree: 680b683dfa58daefbd92f47f16b3fa6227e7a86d
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A privacy fix (P1, from a live check): a project's delete takes its review links with it (each recorded first, naming the project and a digest of the link, never the link's id), a reviewer's reply checks that the shared document still exists, and a link's create is refused once the project's delete has begun.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_project_delete_review_links.py::test_every_reviewer_route_answers_the_link_gone_404_once_the_project_is_deleted[reply]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` was made equal to the author's working tree (voc-mp-m on d2d85fd36, the change unstaged and frozen; the `tree` above is that index's, since nothing was staged), on Python 3.15.2. The author's tree was not edited. Recorded at d2d85fd36, as the author asked.

## Break

Both halves of the fix that close this hole undone together: the project's delete no longer sweeps its review links, and the reply route no longer checks the shared document. Either one alone still refuses the reply (each was run alone: green).

```diff
diff --git a/voc-datalake/lambda/api/projects.py b/voc-datalake/lambda/api/projects.py
--- a/voc-datalake/lambda/api/projects.py
+++ b/voc-datalake/lambda/api/projects.py
@@ -1537,7 +1537,7 @@
     # The review links before any other sweep: a link outliving its project would still take a reviewer's reply into
     # the deleted series. Each link's audit row first, then its rows; the series' comment threads stay (an erasure
     # by email finds them, shared/project_keys.py ``deployment_series_registry_key``).
-    _delete_project_review_links(project_id, project_key, actor)
+
 
     # Keep tombstoned META forever. Guarded writers either committed before the
     # fence (and are visible to these strongly consistent scans) or fail after
diff --git a/voc-datalake/lambda/shared/document_review_routes.py b/voc-datalake/lambda/shared/document_review_routes.py
--- a/voc-datalake/lambda/shared/document_review_routes.py
+++ b/voc-datalake/lambda/shared/document_review_routes.py
@@ -337,7 +337,6 @@
     replies into the deleted series)."""
     viewer, share, workspace = _reviewer(share_id)
     text = comments.validate_reply(json_object_body(app))
-    _review_document(share, workspace=workspace)
     thread = comments.get_thread(_table(), str(share['project_id']), str(share['series_id']), comment_id,
                                  workspace=workspace)
     if thread is None or not comments.is_reviewer_thread(thread, viewer.email):
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_project_delete_review_links.py F       [100%]
voc-datalake/lambda/api/test/test_project_delete_review_links.py:86: in test_every_reviewer_route_answers_the_link_gone_404_once_the_project_is_deleted
E   AssertionError: assert (200, {'threa...on': 2, ...}}) == (404, {'succe... turned off'})
E     
E     At index 0 diff: 200 != 404
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_project_delete_review_links.py::test_every_reviewer_route_answers_the_link_gone_404_once_the_project_is_deleted[reply]
========================= 1 failed, 1 warning in 1.45s =========================
```

## Green

After `projects.py` and `document_review_routes.py` were copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_project_delete_review_links.py .       [100%]
========================= 1 passed, 1 warning in 2.51s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_project_delete_review_links.py .       [100%]
========================= 1 passed, 1 warning in 2.14s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_project_delete_review_links.py .       [100%]
========================= 1 passed, 1 warning in 1.47s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Once the project is deleted, the reply route through its link must answer the link-gone 404, as reading and commenting do.
- **Real path.** The projects API (`projects.delete_project`) and the reviewer routes run over the suite's moto table, the store edge; only the delete's S3 and voc-jobs sweeps are stubbed.
- **Not a tautology.** The expected statuses, answers and keys are literals of the test or rows read back from the table, not values the code under test computed.
- **Fails on the break.** With both halves of the fix undone, the reply is answered 200 (line 86); either half alone already refuses it.
- **Stable.** Green 3/3 after the restore (and its file, 17 passed, before the breaks); no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged again** by voc-eval/39 after the author fixed two other cases of this file (its digest moved), and document_share.py's cancellation read moved to shared/aws.py: the Break, Red and Green above are this run's, the same break as before.
