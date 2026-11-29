---
item: 7.148.00
test: voc-datalake/lambda/api/test/test_project_delete_review_links.py::test_no_link_is_made_once_the_projects_delete_has_begun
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_project_delete_review_links.py::test_no_link_is_made_once_the_projects_delete_has_begun
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` was made equal to the author's working tree (voc-mp-m on d2d85fd36, the change unstaged and frozen; the `tree` above is that index's, since nothing was staged), on Python 3.15.2. The author's tree was not edited. Recorded at d2d85fd36, as the author asked.

## Break

A link's create no longer carries the project's delete fence (`not_being_deleted`).

```diff
diff --git a/voc-datalake/lambda/shared/document_share.py b/voc-datalake/lambda/shared/document_share.py
--- a/voc-datalake/lambda/shared/document_share.py
+++ b/voc-datalake/lambda/shared/document_share.py
@@ -186,7 +186,6 @@
         entries += _deployment_rows(table, project_id, series['series_id'], share_id, now.isoformat())
     # The project's delete fence: a link made once the delete began, after its review links' sweep had run, would
     # outlive the project.
-    entries.append(not_being_deleted(projects_table_name(table), project_id, workspace=workspace))
     # Its index in the transaction sent: a workspace's one outside entry (the route) goes first (shared/project_writes.py).
     fence_index = len(entries) - 1 + (route is not None)
     try:
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_project_delete_review_links.py F       [100%]
voc-datalake/lambda/api/test/test_project_delete_review_links.py:208: in test_no_link_is_made_once_the_projects_delete_has_begun
E   Failed: DID NOT RAISE ConflictError
FAILED voc-datalake/lambda/api/test/test_project_delete_review_links.py::test_no_link_is_made_once_the_projects_delete_has_begun
========================= 1 failed, 1 warning in 1.51s =========================
```

## Green

After `document_share.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_project_delete_review_links.py .       [100%]
========================= 1 passed, 1 warning in 1.99s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_project_delete_review_links.py .       [100%]
========================= 1 passed, 1 warning in 1.31s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_project_delete_review_links.py .       [100%]
========================= 1 passed, 1 warning in 1.99s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A link's create on a project whose delete has begun must be refused with the being-deleted conflict and make nothing.
- **Real path.** The projects API (`projects.delete_project`) and the reviewer routes run over the suite's moto table, the store edge; only the delete's S3 and voc-jobs sweeps are stubbed.
- **Not a tautology.** The expected statuses, answers and keys are literals of the test or rows read back from the table, not values the code under test computed.
- **Fails on the break.** With the create no longer carrying the delete's fence, the link is made (line 208).
- **Stable.** Green 3/3 after the restore (and its file, 17 passed, before the breaks); no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged again** by voc-eval/39 after the author fixed two other cases of this file (its digest moved), and document_share.py's cancellation read moved to shared/aws.py: the Break, Red and Green above are this run's, the same break as before.
