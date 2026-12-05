---
item: 7.313.00
test: voc-datalake/lambda/api/test/test_design_objects_workspace.py::test_a_workspace_admin_uploads_the_workspaces_own_logo
digest: 52be8cc314d1083f1e767e05b51e51b2e6f6bc11562c9e149389413a42ab0498
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-i/author
sha: f55325f6b
tree: dae0178fbcc7b4c3f49eac9b22cf5d94697199da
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_design_objects_workspace.py::test_a_workspace_admin_uploads_the_workspaces_own_logo
```

Every run below is this command, run from the root of a scratch tree checked out at f55325f6b (the carry's base) whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carried staged tree (`diff -rq` empty). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

A workspace's logo upload is keyed under the deployment's prefix. In the scratch tree:

```diff
--- a/voc-datalake/lambda/api/settings_handler.py
+++ b/voc-datalake/lambda/api/settings_handler.py
@@ -1704,1 +1704,1 @@
-    target = {'s3_key': design_references.upload_key(company_context.new_id('logo'), ext, workspace=scope.workspace),
+    target = {'s3_key': design_references.upload_key(company_context.new_id('logo'), ext, workspace=None),
```

## Red

```
____________ test_a_workspace_admin_uploads_the_workspaces_own_logo ____________
<scratch>/voc-datalake/lambda/api/test/test_design_objects_workspace.py:76: in test_a_workspace_admin_uploads_the_workspaces_own_logo
    assert pending.startswith(f'{A_PREFIX}logo_')
E   AssertionError: assert False
E    +  where False = <built-in method startswith of str object at 0xe3ff53e611d0>('ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8/company-context/design/logo_')
E    +    where <built-in method startswith of str object at 0xe3ff53e611d0> = 'company-context/design/logo_1cfdda63133f.png'.startswith
FAILED <scratch>/voc-datalake/lambda/api/test/test_design_objects_workspace.py::test_a_workspace_admin_uploads_the_workspaces_own_logo
============================== 1 failed in 1.10s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_design_objects_workspace.py::test_a_workspace_admin_uploads_the_workspaces_own_logo
============================== 1 passed in 1.02s ===============================
```

```
============================== 1 passed in 0.92s ===============================
```

```
============================== 1 passed in 0.92s ===============================
```

## Reasons

- **tests_item**: A's admin's logo upload signs a PUT for a key under A's own prefix and records it pending on A's row only.
- **real_path**: the settings Lambda's own routes and worker over moto's tables and S3 (the cross-workspace settings world), with the handler's own scope, keys, gate and the workspace layer; the seam's `RESOLVE` set on by the test, as the flip will set it. Only CloudFront's signer and the worker's invoke are faked (the edges).
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected statuses, prefixes, keys, rows and objectives are the test's literals or rows and
  objects read back from moto, not values the code computed.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/api/test/` under the testpaths, with no skip mark.
