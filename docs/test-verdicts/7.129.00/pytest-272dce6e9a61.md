---
item: 7.129.00
test: voc-datalake/lambda/api/test/test_comment_routes_workspace.py::test_a_members_list_holds_their_workspaces_threads_only
digest: 5fbad41c8564f49c109caba97701646dd5c7386ffa03db51f63b74c4e5ba895b
verdict: ACCEPT
evaluator: voc-eval/27
author: voc-mp-d/author
sha: 6f8c7adfb
tree: aa58ee1ba56c35196f766033e2ce2af146c68cda
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A document's comment threads take the request's workspace through 7.103.00's seam (3h-S5 part 1): with the seam on, a member lists, opens, replies on, reopens and deletes the threads of their workspace's document only, never the deployment's or another workspace's of the same ids; a thread delete's record names the workspace; a workspace viewer reads the threads but changes nobody else's; the review link's routes stay refused in a workspace until part 2. With the seam off, as in every deployment until the flip, everything is the deployment's as before.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_comment_routes_workspace.py::test_a_members_list_holds_their_workspaces_threads_only
```

Every run below is this command, run from the root of a scratch tree at 6f8c7adfb (voc-mp-i's base, on origin)
with the change copied in from voc-mp-i's working tree, where the author left it unstaged: its 16 files, among them
`test_comment_routes_workspace.py` (sha256 11c35dbe516955f1...), `document_review_routes.py` (d600a7597799...),
`projects_handler.py` (386d2caecd7f...) and `project_access.py` (52f05ded13a7...). The `tree` above is therefore the
base's (nothing was staged); the change is named by those files. Recorded at 6f8c7adfb as voc-lead asked. Python
3.15.2. The author's tree was not edited.

## Break

The comment routes' scope is the deployment's again (`_project_scope` returns None), as before this release.

```diff
diff --git a/voc-datalake/lambda/shared/document_review_routes.py b/voc-datalake/lambda/shared/document_review_routes.py
--- a/voc-datalake/lambda/shared/document_review_routes.py
+++ b/voc-datalake/lambda/shared/document_review_routes.py
@@ -70,7 +70,7 @@
     (shared/project_request_scope.py ``held_scope``; the deployment's until the flip, 3h-S12), whose gate decided the
     project in it with the caller's membership there. In a workspace the middleware serves the comment routes only
     (3h-S5, part 1); the review link's routes stay refused there by name until part 2."""
-    return held_scope(app.context).workspace
+    return None
 
 
 def _delete_target(workspace: WorkspaceScope | None, **ids: str) -> dict[str, str]:
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_comment_routes_workspace.py F
voc-datalake/lambda/api/test/test_comment_routes_workspace.py:193: in test_a_members_list_holds_their_workspaces_threads_only
E   assert 404 == 200
FAILED voc-datalake/lambda/api/test/test_comment_routes_workspace.py::test_a_members_list_holds_their_workspaces_threads_only
========================= 1 failed, 1 warning in 0.98s =========================
```

## Green

After `document_review_routes.py` was copied back and compared byte-identical to voc-mp-i's working-tree file:

```
collected 1 item
voc-datalake/lambda/api/test/test_comment_routes_workspace.py .
========================= 1 passed, 1 warning in 0.96s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_comment_routes_workspace.py .
========================= 1 passed, 1 warning in 0.88s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_comment_routes_workspace.py .
========================= 1 passed, 1 warning in 1.01s =========================
```

(The one warning is the hypothesis plugin's note about `norecursedirs`, the same on every test of the suite.)

## Reasons

- **Tests the item.** A's editor lists the threads of A's document; the list must hold A's thread only, the deployment's and B's threads of the same ids left out. Broken, A's project is looked up in the deployment's scope: 404 (line 193).
- **Real path.** The projects API runs end to end through the seam, the
  workspace resolver and the project gate over a moto table (the store edge), each scope with its own document and threads of the same ids; the
  seam's `RESOLVE` is turned on by the fixture (off in the seam-off cases), as the flip will.
- **Not a tautology.** Statuses, texts and keys are literals or rows read back from the table.
- **Stable.** Green 3/3 after the restore (and the whole file, 44 passed, before the breaks); moto, no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged again** (voc-eval/27, tree aa58ee1b: an imported test suite changed, so the digest moved): the same break (voc-datalake/lambda/shared/document_review_routes.py) red at line 209, green 3/3 (0.88, 0.89, 0.89 s).
