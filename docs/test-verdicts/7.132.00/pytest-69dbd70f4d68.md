---
item: 7.132.00
test: voc-datalake/lambda/api/test/test_review_links_workspace.py::test_a_revoke_turns_off_its_own_workspaces_link_only
digest: 9a41a11df9fbc4926edbb88cd92ec048391b0786c8fd4e1f1a37291758d8cbeb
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

A document's review link and its reviewers take the request's workspace (3h-S5 part 2): with the seam on, a member makes, reads and revokes the link of their workspace's document there only (the deployment keeps a routing row naming the workspace); a reviewer opening a workspace's link reads and comments on that workspace's document only, and only while the workspace is active; a link of a workspace being deleted is gone before its row is read; the board's sign-up trigger admits a workspace link's audience only while the workspace is active, reading the link from that workspace. With the seam off, as in every deployment until the flip, every link is the deployment's as before.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_review_links_workspace.py::test_a_revoke_turns_off_its_own_workspaces_link_only
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` was made equal to
voc-mp-i's working tree (the change unstaged on c9f771fc1; the `tree` above is that index's, since nothing was staged),
on Python 3.15.2. Recorded at 6f8c7adfb as the author asked. The author's tree was not edited.

## Break

The revoke turns off a link in the deployment's scope again (the revoke's `workspace=None`).

```diff
diff --git a/voc-datalake/lambda/shared/document_review_routes.py b/voc-datalake/lambda/shared/document_review_routes.py
--- a/voc-datalake/lambda/shared/document_review_routes.py
+++ b/voc-datalake/lambda/shared/document_review_routes.py
@@ -259,7 +259,7 @@
     workspace = _project_scope()
     _, series = _series(project_id, document_id, workspace=workspace)
     revoked = document_share.revoke_share(_table(), project_id, series['series_id'], _member_author()['name'],
-                                          workspace=workspace)
+                                          workspace=None)
     return {'success': True, 'revoked': revoked}
 
 
```

## Red

```
_____________ test_a_revoke_turns_off_its_own_workspaces_link_only _____________
<scratch>/voc-datalake/lambda/api/test/test_review_links_workspace.py:145: in test_a_revoke_turns_off_its_own_workspaces_link_only
    assert _share(world, 'DELETE', ED, P_A, WS_A) == (200, {'success': True, 'revoked': True})
E   AssertionError: assert (200, {'succe...oked': False}) == (200, {'succe...voked': True})
E     
E     At index 1 diff: {'success': True, 'revoked': False} != {'success': True, 'revoked': True}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_review_links_workspace.py::test_a_revoke_turns_off_its_own_workspaces_link_only
============================== 1 failed in 0.80s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_review_links_workspace.py::test_a_revoke_turns_off_its_own_workspaces_link_only
============================== 1 passed in 0.77s ===============================
```

```
============================== 1 passed in 0.76s ===============================
```

```
============================== 1 passed in 0.77s ===============================
```

## Reasons

- **Tests the item.** B's and A's links of the same document id: A's revoke must turn off A's link only. Broken, nothing of A's is revoked (line 145).
- **Real path.** The routes run end to end over a moto table (the store edge), the seam's `RESOLVE` turned on by the
  fixture; the trigger runs its handler over moto tables; the key test compares the product's own functions.
- **Not a tautology.** Statuses, keys and rows are literals or read back from the tables.
- **Stable.** Green 3/3 after the restore (and the seven suites of this change, 200 passed, before the breaks); no
  clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged again** by voc-eval2/1 on tree aa1cb7fd at e47b74861 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
