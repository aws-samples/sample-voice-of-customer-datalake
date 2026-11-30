---
item: 7.132.00
test: voc-datalake/lambda/api/test/test_review_links_workspace.py::test_a_link_made_in_a_workspace_is_its_own_row_routed_from_the_deployment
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_review_links_workspace.py::test_a_link_made_in_a_workspace_is_its_own_row_routed_from_the_deployment
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` was made equal to
voc-mp-i's working tree (the change unstaged on c9f771fc1; the `tree` above is that index's, since nothing was staged),
on Python 3.15.2. Recorded at 6f8c7adfb as the author asked. The author's tree was not edited.

## Break

The link routes' scope is the deployment's again (`_project_scope` returns None).

```diff
diff --git a/voc-datalake/lambda/shared/document_review_routes.py b/voc-datalake/lambda/shared/document_review_routes.py
--- a/voc-datalake/lambda/shared/document_review_routes.py
+++ b/voc-datalake/lambda/shared/document_review_routes.py
@@ -69,7 +69,7 @@
     """The workspace of a member route's project: the request's scope as the projects API's middleware resolved it
     (shared/project_request_scope.py ``held_scope``; the deployment's until the flip, 3h-S12), whose gate decided the
     project in it with the caller's membership there."""
-    return held_scope(app.context).workspace
+    return None
 
 
 def _caller() -> Caller:
```

## Red

```
__ test_a_link_made_in_a_workspace_is_its_own_row_routed_from_the_deployment ___
<scratch>/voc-datalake/lambda/api/test/test_review_links_workspace.py:121: in test_a_link_made_in_a_workspace_is_its_own_row_routed_from_the_deployment
    share_id = _made(world, ED, P_A, WS_A)
               ^^^^^^^^^^^^^^^^^^^^^^^^^^^
<scratch>/voc-datalake/lambda/api/test/test_review_links_workspace.py:75: in _made
    assert (status, answer.get('created')) == (200, True)
E   assert (404, None) == (200, True)
E     
E     At index 0 diff: 404 != 200
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_review_links_workspace.py::test_a_link_made_in_a_workspace_is_its_own_row_routed_from_the_deployment
============================== 1 failed in 0.77s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_review_links_workspace.py::test_a_link_made_in_a_workspace_is_its_own_row_routed_from_the_deployment
============================== 1 passed in 0.75s ===============================
```

```
============================== 1 passed in 0.75s ===============================
```

```
============================== 1 passed in 0.76s ===============================
```

## Reasons

- **Tests the item.** A's editor makes a link on A's document; it must be A's own row, with a routing row in the deployment's registry naming A. Broken, the make is refused (404), so the file's `_made` check (line 75, from line 121) finds no `created`: inside the assertion statement.
- **Real path.** The routes run end to end over a moto table (the store edge), the seam's `RESOLVE` turned on by the
  fixture; the trigger runs its handler over moto tables; the key test compares the product's own functions.
- **Not a tautology.** Statuses, keys and rows are literals or read back from the tables.
- **Stable.** Green 3/3 after the restore (and the seven suites of this change, 200 passed, before the breaks); no
  clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged again** by voc-eval2/1 on tree aa1cb7fd at e47b74861 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
