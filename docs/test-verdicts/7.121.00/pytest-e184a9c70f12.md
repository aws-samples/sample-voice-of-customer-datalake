---
item: 7.121.00
test: voc-datalake/lambda/api/test/test_persona_grounding_workspace.py::test_with_the_seam_off_the_pack_is_the_deployments_whatever_the_header
digest: 9892c94662e21f7e07a86578c4c293ef06c4294cb894030e5722e200eb245824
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

The personas' evidence (the pack, its freshness and the refresh) takes the request's workspace through 7.103.00's seam (3h-S3c part 2): with the seam on, a workspace's pack quotes only its own reviews, follows its own project's filters and its own copy of a cited review, its freshness counts only its own reviews, a refresh writes only its own persona, and another workspace's member or a non-member gets the one 404 before any read. With the seam off, as in every deployment until the flip, everything is the deployment's as before.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_persona_grounding_workspace.py::test_with_the_seam_off_the_pack_is_the_deployments_whatever_the_header
```

Every run below is this command, run from the root of a scratch tree whose files were written from the staged blobs
of the change (tree 0c65aa10 on 6df974e61, `git show :PATH`), on Python 3.15.2. The author's tree was not edited.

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
voc-datalake/lambda/api/test/test_persona_grounding_workspace.py F       [100%]
voc-datalake/lambda/api/test/test_persona_grounding_workspace.py:256: in test_with_the_seam_off_the_pack_is_the_deployments_whatever_the_header
E   AssertionError: assert (404, {'succe...e not found'}) == (200, {'perso..., 'limit': 8})
E     At index 0 diff: 404 != 200
FAILED voc-datalake/lambda/api/test/test_persona_grounding_workspace.py::test_with_the_seam_off_the_pack_is_the_deployments_whatever_the_header
========================= 1 failed, 1 warning in 0.95s =========================
```

## Green

After `project_request_scope.py` was copied back and compared byte-identical to the staged blob:

```
collected 1 item
voc-datalake/lambda/api/test/test_persona_grounding_workspace.py .       [100%]
========================= 1 passed, 1 warning in 0.69s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_persona_grounding_workspace.py .       [100%]
========================= 1 passed, 1 warning in 0.70s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_persona_grounding_workspace.py .       [100%]
========================= 1 passed, 1 warning in 0.68s =========================
```

(The one warning is the hypothesis plugin's note about `norecursedirs`, the same on every test of the suite.)

## Reasons

- **Tests the item.** With `RESOLVE` off (production today), the deployment's pack with a header naming A must equal the one without. Broken, the header is resolved and the request is refused (line 256).
- **Real path.** The projects API's grounding routes run end to end through the seam, the workspace resolver, the
  project gate and `shared/persona_grounding.py` over a moto table (the store edge, with each scope's own persona and
  reviews); the seam's `RESOLVE` is turned on by the fixture (off in the seam-off case), as the flip will.
- **Not a tautology.** The texts, counts and rows asserted are the fixture's literals or rows read back from the table.
- **Stable.** Green 3/3 after the restore (and the whole file, 22 passed, before the breaks); moto, no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Re-recorded.** Moved to 328e8c631 (tree ab7912ea) when this release was carried onto origin: its test file, the suite it imports and every product file of the break are byte-identical to the tree judged (0c65aa10), so the break, the red and the greens above stand.
- **Judged again** (voc-eval/27, tree aa58ee1b: an imported test suite changed, so the digest moved): the same break (voc-datalake/lambda/shared/project_request_scope.py) red at line 256, green 3/3 (1.82, 1.05, 4.24 s).
