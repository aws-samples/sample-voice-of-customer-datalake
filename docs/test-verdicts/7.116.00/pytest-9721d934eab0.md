---
item: 7.116.00
test: voc-datalake/lambda/api/test/test_decision_routes_workspace.py::test_with_the_seam_off_a_decision_is_created_in_the_deployments_project_whatever_the_header
digest: 02ac370f87f9da97c2d2a88f8ee9745674e6cb9ed8b8c9edc6889e2ae4653110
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

A project's decision create and edit take the request's workspace through 7.103.00's seam (3h-S3c part 1): with the seam on, a workspace's decision and the evidence it cites live in that workspace's project only, another workspace's member and a non-member get the one 404 before any read, and Pursue stays refused in a workspace under 3h-S8. With the seam off, as in every deployment until the flip, nothing changes: a decision is the deployment's whatever the header names.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_decision_routes_workspace.py::test_with_the_seam_off_a_decision_is_created_in_the_deployments_project_whatever_the_header
```

Every run below is this command, run from the root of a scratch tree whose files were written from the staged blobs
of the change (tree 0c65aa10 on 6df974e61, after 7.118.00 changed the helper suite it imports, `git show :PATH`), on Python 3.15.2. The author's tree was not edited.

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
_ test_with_the_seam_off_a_decision_is_created_in_the_deployments_project_whatever_the_header _
<scratch>/voc-datalake/lambda/api/test/test_decision_routes_workspace.py:231: in test_with_the_seam_off_a_decision_is_created_in_the_deployments_project_whatever_the_header
    assert status == 200
E   assert 404 == 200
FAILED <scratch>/voc-datalake/lambda/api/test/test_decision_routes_workspace.py::test_with_the_seam_off_a_decision_is_created_in_the_deployments_project_whatever_the_header
============================== 1 failed in 0.73s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_decision_routes_workspace.py::test_with_the_seam_off_a_decision_is_created_in_the_deployments_project_whatever_the_header
============================== 1 passed in 0.74s ===============================
```

```
============================== 1 passed in 0.74s ===============================
```

```
============================== 1 passed in 0.72s ===============================
```

## Reasons

- **Tests the item.** With `RESOLVE` off (production today), a deployment admin's create naming A is the same as
  one with no header: both rows in the deployment's project, equal but for their minted fields, its count raised by
  two, and A's project unreachable from the deployment's scope.
- **Fails on the break.** Resolving the header sends the create into A, where the deployment's project does not
  exist: line 231, a 404.
- **Real path.** `projects_handler`'s routes run end to end through the seam, the workspace resolver and the
  project gate over a moto table (the store edge), the identity provider a test double; the seam's `RESOLVE` is
  turned on by the fixture (off in the seam-off case), as the flip will.
- **Not a tautology.** Statuses, error texts and keys are literals or rows read back from the table, not values the
  code under test computed.
- **Stable.** Green 3/3 after the restore (and the whole file, 18 passed, before the breaks); moto, no clock or
  sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Re-recorded.** Moved to 328e8c631 (tree ab7912ea) when this release was carried onto origin: its test file, the suite it imports and every product file of the break are byte-identical to the tree judged (0c65aa10), so the break, the red and the greens above stand.
- **Judged again** by voc-eval2/1 on tree aa1cb7fd at e47b74861 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
