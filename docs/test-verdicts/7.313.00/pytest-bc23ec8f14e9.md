---
item: 7.313.00
test: voc-datalake/lambda/api/test/test_design_objects_workspace.py::test_a_workspaces_refresh_names_the_workspace_to_the_worker
digest: db6c17a17fb0ccbf72c4556bdbafa35462121bbda064311847c565ce575fd9e5
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-i/author
sha: c92ac348a
tree: f9877e613d9b0839a347874122bdcdf655a64535
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Company context per workspace, part 2a, behind the projects seam: a workspace's design objects are its own, under
`ws/{ws}/company-context/design/`.
- The logo upload, a drafted logo, "Use this logo", and an upload or GitHub reference's create, refresh, archive and
  apply act in the request's workspace. Every key is built from the resolved scope; another scope's id or key gets the
  404 of one that exists nowhere, and is never signed or copied.
- The settings worker runs in the workspace its event names, never with the deployment's design-tool tokens or the
  browser render. A workspace's archive drops its copies' keys and keeps the objects until its hard delete.
- Memory's objective alignment reads the workspace's own company objectives with the switch on.
- The design-tool tokens and website and Figma references stay refused by name (409) in a workspace until part 2b.
- With the seam off (`RESOLVE` off, as in production until the flip) every route is the deployment's, as before.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_design_objects_workspace.py::test_a_workspaces_refresh_names_the_workspace_to_the_worker
```

Every run below is this command, run from the root of a scratch tree checked out at f55325f6b (the carry's base) whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carried staged tree (`diff -rq` empty). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

A workspace's refresh is handed to the worker with no workspace named. In the scratch tree:

```diff
--- a/voc-datalake/lambda/api/settings_handler.py
+++ b/voc-datalake/lambda/api/settings_handler.py
@@ -1870,1 +1870,1 @@
-    payload = workspace_payload({'action': action, 'ref_id': ref_id, **payload_fields()}, scope.context)
+    payload = workspace_payload({'action': action, 'ref_id': ref_id, **payload_fields()}, None)
```

## Red

```
_________ test_a_workspaces_refresh_names_the_workspace_to_the_worker __________
<scratch>/voc-datalake/lambda/api/test/test_design_objects_workspace.py:155: in test_a_workspaces_refresh_names_the_workspace_to_the_worker
    assert (payload['ref_id'], payload['workspace_id']) == (ref_id, WS_A)
                               ^^^^^^^^^^^^^^^^^^^^^^^
E   KeyError: 'workspace_id'
FAILED <scratch>/voc-datalake/lambda/api/test/test_design_objects_workspace.py::test_a_workspaces_refresh_names_the_workspace_to_the_worker
============================== 1 failed in 0.94s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_design_objects_workspace.py::test_a_workspaces_refresh_names_the_workspace_to_the_worker
============================== 1 passed in 0.88s ===============================
```

```
============================== 1 passed in 0.86s ===============================
```

```
============================== 1 passed in 0.87s ===============================
```

## Reasons

- **tests_item**: A's refresh of its upload reference answers 202 and hands the worker an event naming the reference and A.
- **real_path**: the settings Lambda's own routes and worker over moto's tables and S3 (the cross-workspace settings world), with the handler's own scope, keys, gate and the workspace layer; the seam's `RESOLVE` set on by the test, as the flip will set it. Only CloudFront's signer and the worker's invoke are faked (the edges).
- **fails_on_break**: with the break above, the test is red at its own check (Red: the worker's event has no `workspace_id`, a KeyError at the test's own read of it).
- **not_tautology**: the expected statuses, prefixes, keys, rows and objectives are the test's literals or rows and
  objects read back from moto, not values the code computed.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/api/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree f9877e61 at c92ac348a (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
