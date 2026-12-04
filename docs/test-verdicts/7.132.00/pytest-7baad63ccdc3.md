---
item: 7.132.00
test: voc-datalake/lambda/api/test/test_review_links_workspace.py::test_a_link_of_a_workspace_not_active_is_gone_before_its_row_is_read[deleting]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_review_links_workspace.py::test_a_link_of_a_workspace_not_active_is_gone_before_its_row_is_read[deleting]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at cf863f02f, the carry's base.
voc-mp-i's working tree (the change unstaged on c9f771fc1; the `tree` above is that index's, since nothing was staged),
on Python 3.15.2. Recorded at 6f8c7adfb as the author asked. The author's tree was not edited.

## Break

`require_share_for` no longer checks the routed workspace's status before reading its link.

```diff
diff --git a/voc-datalake/lambda/shared/document_share.py b/voc-datalake/lambda/shared/document_share.py
--- a/voc-datalake/lambda/shared/document_share.py
+++ b/voc-datalake/lambda/shared/document_share.py
@@ -329,7 +329,7 @@
         raise NotFoundError(LINK_GONE)
     share, workspace = read_share_route(table, share_id)
     if workspace is not None:
-        if workspace_active is None or not workspace_active(workspace):
+        if False:
             raise NotFoundError(LINK_GONE)
         share = routed_share(share_id, _get(table, review_link_key(share_id, workspace=workspace), workspace))
     if share is None or not share_admits(share, email_lc, _now_epoch()):
```

## Red

```
_ test_a_link_of_a_workspace_not_active_is_gone_before_its_row_is_read[deleting] _
<scratch>/voc-datalake/lambda/api/test/test_review_links_workspace.py:201: in test_a_link_of_a_workspace_not_active_is_gone_before_its_row_is_read
    assert _review(world, share_id) == LINK_GONE
E   AssertionError: assert (500, {'error...r occurred.'}) == (404, {'succe... turned off'})
E     
E     At index 0 diff: 500 != 404
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_review_links_workspace.py::test_a_link_of_a_workspace_not_active_is_gone_before_its_row_is_read[deleting]
============================== 1 failed in 0.83s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_review_links_workspace.py::test_a_link_of_a_workspace_not_active_is_gone_before_its_row_is_read[deleting]
============================== 1 passed in 0.80s ===============================
```

```
============================== 1 passed in 0.80s ===============================
```

```
============================== 1 passed in 0.79s ===============================
```

## Reasons

- **Tests the item.** A link of a workspace being deleted must be the one 404 of a link turned off, before its row is read. Broken, the read goes on and fails (500) (line 200).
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
