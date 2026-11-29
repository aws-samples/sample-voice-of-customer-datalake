---
item: 7.126.00
test: voc-datalake/lambda/api/test/test_deletes_workspace.py::test_with_the_seam_off_a_document_delete_is_the_deployments_whatever_the_header
digest: 7e9b93fc27098e6e28f74f894d277ae382afe2e7880b116fed2e2943f5140d6a
verdict: ACCEPT
evaluator: voc-eval/73
author: voc-mp-d/author
sha: a5c3253c3
tree: b5fb145a15864d9d0768d5e310b2741ef82dba13
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A project's document delete and persona delete take the request's workspace through 7.103.00's seam (3h-S4 part 1): with the seam on, a member's delete removes the workspace's own document, or its persona and avatar, and nothing of the deployment's or another workspace's; the delete's record names its workspace; a prototype's delete stays refused in a workspace (its HTML is the prototype builder's) and deletes nothing; a workspace viewer deletes nothing; a caller outside the workspace gets the one 404 before any read. With the seam off, as in every deployment until the flip, both deletes are the deployment's as before.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_deletes_workspace.py::test_with_the_seam_off_a_document_delete_is_the_deployments_whatever_the_header
```

Every run below is this command, run from the root of a scratch tree whose files were written from the staged blobs
of the change (tree 4338aa6b on voc-mp-d's 024bd630f, `git show :PATH`), on Python 3.15.2. Recorded at 31cd8ce0d
(7.116.00, on origin and an ancestor of the author's HEAD), as voc-lead asked. The author's tree was not edited.

## Break

`project_scope` resolves `X-Workspace-Id` even with `RESOLVE` off, as if the flip had happened.

```diff
diff --git a/voc-datalake/lambda/shared/project_request_scope.py b/voc-datalake/lambda/shared/project_request_scope.py
--- a/voc-datalake/lambda/shared/project_request_scope.py
+++ b/voc-datalake/lambda/shared/project_request_scope.py
@@ -70,8 +70,6 @@
 def project_scope(event: Mapping[str, Any], *, fresh: bool) -> ProjectScope:
     """The request's ``ProjectScope``: ``DEPLOYMENT`` while ``RESOLVE`` is off (today) or the request names no
     workspace; else its resolved workspace and the caller's membership (see the module docstring)."""
-    if not RESOLVE:
-        return DEPLOYMENT
     # A fault while resolving answers the resolver's fixed 500 (the AWS text stays in the log).
     context = request_workspace(dict(event), WORKSPACE_FAULT, fresh=fresh, elevate=False)
     if context is None:
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_deletes_workspace.py F                 [100%]
voc-datalake/lambda/api/test/test_deletes_workspace.py:207: in test_with_the_seam_off_a_document_delete_is_the_deployments_whatever_the_header
E   assert 404 == 200
FAILED voc-datalake/lambda/api/test/test_deletes_workspace.py::test_with_the_seam_off_a_document_delete_is_the_deployments_whatever_the_header
========================= 1 failed, 1 warning in 0.76s =========================
```

## Green

After `project_request_scope.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_deletes_workspace.py .                 [100%]
========================= 1 passed, 1 warning in 0.74s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_deletes_workspace.py .                 [100%]
========================= 1 passed, 1 warning in 0.74s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_deletes_workspace.py .                 [100%]
========================= 1 passed, 1 warning in 0.74s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** With `RESOLVE` off (production today), a deployment admin's document delete naming A deletes the deployment's document as without a header. Broken, the header is resolved and the request is refused (line 207).
- **Real path.** The projects API runs end to end through the seam, the
  workspace resolver and the project gate over a moto table (the store edge), each scope with its own document, persona and avatar; the
  seam's `RESOLVE` is turned on by the fixture (off in the seam-off cases), as the flip will.
- **Not a tautology.** Statuses, texts and keys are literals or rows read back from the table.
- **Stable.** Green 3/3 after the restore (and the whole file, 17 passed, before the breaks); moto, no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged again** (voc-eval/29, tree ebdb83af: an imported test suite changed, so the digest moved): the same break (voc-datalake/lambda/shared/project_request_scope.py) red at line 207, green 3/3 (0.75, 0.75, 0.77 s).
- **Judged again** by voc-eval/73 on tree b5fb145a (the test file or a suite it imports changed, so its digest moved): the Break, Red and Green above are that run's, made in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
