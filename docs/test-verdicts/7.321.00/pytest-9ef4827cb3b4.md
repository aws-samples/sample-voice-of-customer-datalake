---
item: 7.321.00
test: voc-datalake/lambda/api/test/test_design_objects_workspace.py::test_a_workspaces_design_system_shows_whether_its_own_tokens_are_set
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_design_objects_workspace.py::test_a_workspaces_design_system_shows_whether_its_own_tokens_are_set
```

Every run below is this command, run from the root of a scratch tree checked out at c92ac348a (the author's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

A workspace's design system says no token is set, whatever it saved (7.313.00's view put back). In the scratch tree:

```diff
--- a/voc-datalake/lambda/api/settings_handler.py
+++ b/voc-datalake/lambda/api/settings_handler.py
@@ -1634,1 +1634,1 @@
-    view['integrations'] = _integrations_status(_design_tokens(scope.workspace))
+    view['integrations'] = _integrations_status({} if scope.workspace is not None else _read_integration_secret())
```

## Red

```
_____ test_a_workspaces_design_system_shows_whether_its_own_tokens_are_set _____
<scratch>/voc-datalake/lambda/api/test/test_design_objects_workspace.py:574: in test_a_workspaces_design_system_shows_whether_its_own_tokens_are_set
    assert body['integrations'] == {'figma': False, 'github': True}
E   AssertionError: assert {'figma': Fal...ithub': False} == {'figma': Fal...github': True}
E     
E     Omitting 1 identical items, use -vv to show
E     Differing items:
E     {'github': False} != {'github': True}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_design_objects_workspace.py::test_a_workspaces_design_system_shows_whether_its_own_tokens_are_set
============================== 1 failed in 1.41s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_design_objects_workspace.py::test_a_workspaces_design_system_shows_whether_its_own_tokens_are_set
============================== 1 passed in 1.73s ===============================
```

```
============================== 1 passed in 1.35s ===============================
```

```
============================== 1 passed in 1.23s ===============================
```

## Reasons

- **tests_item**: A's member reads `integrations` as A's own (GitHub set, Figma not, while B has Figma set), and never the token itself.
- **real_path**: the settings Lambda's own routes and `_reference_deps` through its Powertools app (the company-context world: workspaces A and B, the settings and workspaces tables, the raw bucket and SSM in moto), with the handler's own scope, gate, tokens read and save (`shared/workspace_credentials.py`) and audit put. The deployment's secret is replaced by a `pytest.fail` so any read or write of it fails the test. The seam's `RESOLVE` is set on by the test, as the flip will set it.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected keys, statuses and audit fields are the test's literals or objects and rows read back from moto, not values the handler computed.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/api/test/` under the testpaths, with no skip mark.
