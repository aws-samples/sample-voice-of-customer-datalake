---
item: 7.148.00
test: voc-datalake/lambda/api/test/test_project_delete_review_links.py::test_a_workspaces_link_is_not_made_once_its_projects_delete_has_begun
digest: 76030b50b403f8be48e38522d37514d62b361590465d7a0280655cbe924d0de7
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: e47b74861
tree: aa1cb7fd51fd98c0428bf6f0d1922a75d80aa24d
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_project_delete_review_links.py::test_a_workspaces_link_is_not_made_once_its_projects_delete_has_begun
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
____ test_a_workspaces_link_is_not_made_once_its_projects_delete_has_begun _____
<scratch>/voc-datalake/lambda/api/test/test_project_delete_review_links.py:241: in test_a_workspaces_link_is_not_made_once_its_projects_delete_has_begun
    with pytest.raises(ConflictError, match='being deleted'):
         ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   Failed: DID NOT RAISE ConflictError
FAILED <scratch>/voc-datalake/lambda/api/test/test_project_delete_review_links.py::test_a_workspaces_link_is_not_made_once_its_projects_delete_has_begun
============================== 1 failed in 0.71s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_project_delete_review_links.py::test_a_workspaces_link_is_not_made_once_its_projects_delete_has_begun
============================== 1 passed in 0.67s ===============================
```

```
============================== 1 passed in 0.66s ===============================
```

```
============================== 1 passed in 0.66s ===============================
```

## Reasons

- **Tests the item.** The same refusal for a workspace's project, whose fence is in the workspace's partition.
- **Real path.** The projects API (`projects.delete_project`) and the reviewer routes run over the suite's moto table, the store edge; only the delete's S3 and voc-jobs sweeps are stubbed.
- **Not a tautology.** The expected statuses, answers and keys are literals of the test or rows read back from the table, not values the code under test computed.
- **Fails on the break.** With the create no longer carrying the delete's fence, the workspace's link is made (line 241).
- **Stable.** Green 3/3 after the restore (and its file, 17 passed, before the breaks); no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged again** by voc-eval2/1 on tree aa1cb7fd at e47b74861 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
