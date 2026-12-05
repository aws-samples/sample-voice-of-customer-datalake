---
item: 7.321.00
test: voc-datalake/lambda/api/test/test_design_objects_workspace.py::test_a_workspaces_worker_takes_its_own_tokens_never_the_deployments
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

Company context per workspace, part 2b, its second slice, behind the projects' switch (`RESOLVE`): a workspace's
own Figma and GitHub tokens.
- `PUT /settings/design-system/integrations` joins `CONTEXT_ROUTES` (the workspace's admins, role read fresh, never
  delegated): in a workspace it reads and writes the workspace's own parameter, `{prefix}/{ws}/credentials/_design_tools`
  (a SecureString under the deployment key; no plugin id names it, the plugins' listing leaves it out, and the hard
  delete's sweep of the credentials path takes it). Only a change is written, and recorded first in `AUDIT#WS#{ws}`
  (kind `design_tool_tokens`, the fields changed, never a value).
- Each scope reads only its own tokens: the design system's view (whether each is set) and the reference worker, a
  workspace's never the deployment's secret nor another workspace's. Figma references are allowed in a workspace
  (`WORKSPACE_REFUSED_KINDS` is `{website}` alone).
- The settings role gets `ssm:GetParameter` and `PutParameter` on that one name under one workspace id, with KMS
  through SSM, and no delete.
- With the switch off, the deployment's secret, as before.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_design_objects_workspace.py::test_a_workspaces_worker_takes_its_own_tokens_never_the_deployments
```

Every run below is this command, run from the root of a scratch tree checked out at c92ac348a (the train's committed
tip, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

A workspace's reference reads get no tokens (7.313.00's rule put back). In the scratch tree:

```diff
--- a/voc-datalake/lambda/api/settings_handler.py
+++ b/voc-datalake/lambda/api/settings_handler.py
@@ -2156,1 +2156,1 @@
-        s3=get_s3_client(), bucket=RAW_DATA_BUCKET, secrets=_design_tokens(workspace, strict=True),
+        s3=get_s3_client(), bucket=RAW_DATA_BUCKET, secrets={} if workspace is not None else _read_integration_secret(),
```

## Red

```
_____ test_a_workspaces_worker_takes_its_own_tokens_never_the_deployments ______
<scratch>/voc-datalake/lambda/api/test/test_design_objects_workspace.py:434: in test_a_workspaces_worker_takes_its_own_tokens_never_the_deployments
    assert (deps.secrets, deps.workspace) == ({'figma_token': 'a-figma'}, WorkspaceScope(WS_A))
E   AssertionError: assert ({}, Workspac...2Y4A5B6C7D8')) == ({'figma_toke...2Y4A5B6C7D8'))
E     
E     At index 0 diff: {} != {'figma_token': 'a-figma'}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_design_objects_workspace.py::test_a_workspaces_worker_takes_its_own_tokens_never_the_deployments
============================== 1 failed in 1.25s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_design_objects_workspace.py::test_a_workspaces_worker_takes_its_own_tokens_never_the_deployments
============================== 1 passed in 1.37s ===============================
```

```
============================== 1 passed in 1.18s ===============================
```

```
============================== 1 passed in 1.19s ===============================
```

## Reasons

- **tests_item**: A's reference worker is handed A's own tokens (never B's, never the deployment's secret, which fails the test if read) and A's scope.
- **real_path**: the settings worker's own `_reference_deps` (with `_design_tokens` and `_workspace_tokens`) in the company-context world (moto: SSM, the settings and workspaces tables).
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected keys, statuses and audit fields are the test's literals or objects and rows read back from moto, not values the handler computed.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/api/test/` under the testpaths, with no skip mark.
