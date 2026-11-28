---
item: 7.116.00
test: voc-datalake/lambda/api/test/test_decision_routes_workspace.py::test_a_members_decision_lands_in_their_workspaces_project_and_is_edited_there
digest: dd4d84d0854cbac63a27a33b48b2c5d2acc48b5ac42c767ecc27ebe97a7f38dd
verdict: ACCEPT
evaluator: voc-eval/7
author: voc-mp-d/author
sha: ecce2e15e525cb9a9979b95196802600d775a0a2
tree: 34337a64dd73c2d2a252512b006ba9e17a428b9e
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_decision_routes_workspace.py::test_a_members_decision_lands_in_their_workspaces_project_and_is_edited_there
```

Every run below is this command, run from the root of a scratch tree whose files were written from the staged blobs
of the change (tree 34337a64 on ecce2e15e, `git show :PATH`), on Python 3.15.2. The author's tree was not edited.

## Break

The create passes no workspace again (`workspace=None`), as before this release.

```diff
diff --git a/voc-datalake/lambda/api/projects_handler.py b/voc-datalake/lambda/api/projects_handler.py
--- a/voc-datalake/lambda/api/projects_handler.py
+++ b/voc-datalake/lambda/api/projects_handler.py
@@ -1250,7 +1250,7 @@
     """Create a decision document (edit access, enforced by the project middleware), in the request's scope."""
     workspace = _request_scope().workspace
     return decision_records.create_decision(get_projects_table(), project_id, json_object_body(app), _request_caller(),
-                                            workspace=workspace)
+                                            workspace=None)


 @app.put("/projects/<project_id>/decisions/<document_id>")
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_decision_routes_workspace.py F         [100%]
voc-datalake/lambda/api/test/test_decision_routes_workspace.py:158: in test_a_members_decision_lands_in_their_workspaces_project_and_is_edited_there
E   assert 400 == 200
FAILED voc-datalake/lambda/api/test/test_decision_routes_workspace.py::test_a_members_decision_lands_in_their_workspaces_project_and_is_edited_there
========================= 1 failed, 1 warning in 0.78s =========================
```

## Green

After `projects_handler.py` was copied back and `cmp` showed it byte-identical to the staged blob:

```
collected 1 item
voc-datalake/lambda/api/test/test_decision_routes_workspace.py .         [100%]
========================= 1 passed, 1 warning in 0.79s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_decision_routes_workspace.py .         [100%]
========================= 1 passed, 1 warning in 0.76s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_decision_routes_workspace.py .         [100%]
========================= 1 passed, 1 warning in 0.80s =========================
```

(The one warning is the hypothesis plugin's note about `norecursedirs`, the same on every test of the suite.)

## Reasons

- **Tests the item.** A's editor creates a decision citing A's own document and edits it, in A. The test asserts
  the 200s, the row's key in A's partition only, the edit's revision and verdict stored there, A's `document_count`
  raised and the deployment's untouched, and no deployment-scope row but its own project's.
- **Fails on the break.** Without the scope the create reads the deployment's partition, where A's project and its
  evidence do not exist: line 158, a 400 for A's own document.
- **Real path.** `projects_handler`'s routes run end to end through the seam, the workspace resolver and the
  project gate over a moto table (the store edge), the identity provider a test double; the seam's `RESOLVE` is
  turned on by the fixture (off in the seam-off case), as the flip will.
- **Not a tautology.** Statuses, error texts and keys are literals or rows read back from the table, not values the
  code under test computed.
- **Stable.** Green 3/3 after the restore (and the whole file, 18 passed, before the breaks); moto, no clock or
  sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
