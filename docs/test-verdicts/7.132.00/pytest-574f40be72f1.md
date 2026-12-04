---
item: 7.132.00
test: voc-datalake/lambda/api/test/test_review_links_workspace.py::test_a_link_made_in_a_workspace_is_its_own_row_routed_from_the_deployment
digest: 1ac9bb870ea062c6e89eee6a0370a671a3fde3ca3174641eb587a13e6962b89a
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: bd21202f1
tree: 3ae5d0e2a8d959c2621b13a0e28d46780a93aae7
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A document's review link and its reviewers take the request's workspace (3h-S5 part 2): with the seam on, a member makes, reads and revokes the link of their workspace's document there only (the deployment keeps a routing row naming the workspace); a reviewer opening a workspace's link reads and comments on that workspace's document only, and only while the workspace is active; a link of a workspace being deleted is gone before its row is read; the board's sign-up trigger admits a workspace link's audience only while the workspace is active, reading the link from that workspace. With the seam off, as in every deployment until the flip, every link is the deployment's as before.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_review_links_workspace.py::test_a_link_made_in_a_workspace_is_its_own_row_routed_from_the_deployment
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at cf863f02f, the carry's base.
voc-mp-i's working tree (the change unstaged on c9f771fc1; the `tree` above is that index's, since nothing was staged),
on Python 3.15.2. Recorded at 6f8c7adfb as the author asked. The author's tree was not edited.

## Break

A workspace link's create no longer writes its routing row in the deployment (`outside=None`): the link and its workspace registry row are made, the deployment's route to it is not.

```diff
diff --git a/voc-datalake/lambda/shared/document_share.py b/voc-datalake/lambda/shared/document_share.py
--- a/voc-datalake/lambda/shared/document_share.py
+++ b/voc-datalake/lambda/shared/document_share.py
@@ -190,7 +190,7 @@
     # Its index in the transaction sent: a workspace's one outside entry (the route) goes first (shared/project_writes.py).
     fence_index = len(entries) - 1 + (route is not None)
     try:
-        transact_project_writes(table, entries, workspace=workspace, outside=route)
+        transact_project_writes(table, entries, workspace=workspace, outside=None)
     except ClientError as error:
         if error.response.get('Error', {}).get('Code') == 'TransactionCanceledException':
             if cancelled_by_condition(error, fence_index):
```

## Red

```
__ test_a_link_made_in_a_workspace_is_its_own_row_routed_from_the_deployment ___
<scratch>/voc-datalake/lambda/api/test/test_review_links_workspace.py:126: in test_a_link_made_in_a_workspace_is_its_own_row_routed_from_the_deployment
    assert route is not None
E   assert None is not None
FAILED <scratch>/voc-datalake/lambda/api/test/test_review_links_workspace.py::test_a_link_made_in_a_workspace_is_its_own_row_routed_from_the_deployment
============================== 1 failed in 0.83s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_review_links_workspace.py::test_a_link_made_in_a_workspace_is_its_own_row_routed_from_the_deployment
============================== 1 passed in 0.81s ===============================
```

```
============================== 1 passed in 0.80s ===============================
```

```
============================== 1 passed in 0.79s ===============================
```

## Reasons

- **Tests the item.** A's editor makes a link on A's document; it must be A's own row, with a routing row in the deployment's registry naming A. Broken, the make is refused (404), so the file's `_made` check (line 75, from line 121) finds no `created`: inside the assertion statement.
- **Real path.** The routes run end to end over a moto table (the store edge), the seam's `RESOLVE` turned on by the
  fixture; the trigger runs its handler over moto tables; the key test compares the product's own functions.
- **Not a tautology.** Statuses, keys and rows are literals or read back from the tables.
- **Stable.** Green 3/3 after the restore (and the seven suites of this change, 200 passed, before the breaks); no
  clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Re-recorded** by voc-eval/145 on voc-lead's carry of voc-mp-e's 19987656c as 7.237.00 (tree 9f0816e9, at cf863f02f): S8-5b's workspace threading changed this test's file, which moved its digest; the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/220 on voc-lead's carry of voc-mp-e's 3h-S12a-1 as 7.294.00 (tree 8aeb3bca, at 2c21dbb4c): its file or one it imports changed (the projects' switch: the request scope and its fixtures), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/221 on voc-lead's carry of voc-mp-e's 3h-S12a-1 as 7.294.00 (tree 70fee7cb, at 2c21dbb4c): its file or one it imports changed (the projects' switch and its landing fix: the request scope, its refusal's sentence and fixtures), which moved its digest. The Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree 3ae5d0e2 at bd21202f1 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
