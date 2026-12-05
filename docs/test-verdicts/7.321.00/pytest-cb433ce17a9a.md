---
item: 7.321.00
test: voc-datalake/lambda/api/test/test_design_objects_workspace.py::test_a_workspace_admin_saves_the_workspaces_own_tokens_only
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_design_objects_workspace.py::test_a_workspace_admin_saves_the_workspaces_own_tokens_only
```

Every run below is this command, run from the root of a scratch tree checked out at c92ac348a (the author's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

The workspace's audit row names every token field, not only the ones that changed. In the scratch tree:

```diff
--- a/voc-datalake/lambda/api/settings_handler.py
+++ b/voc-datalake/lambda/api/settings_handler.py
@@ -1610,1 +1610,1 @@
-                                 {'actor': actor_from_event(app.current_event.raw_event), 'fields': changed})
+                                 {'actor': actor_from_event(app.current_event.raw_event), 'fields': sorted(INTEGRATION_FIELDS)})
```

## Red

```
_________ test_a_workspace_admin_saves_the_workspaces_own_tokens_only __________
<scratch>/voc-datalake/lambda/api/test/test_design_objects_workspace.py:525: in test_a_workspace_admin_saves_the_workspaces_own_tokens_only
    assert (audit['fields'], audit['actor']['sub']) == (['figma_token'], 'sub-ada')
E   AssertionError: assert (['figma_toke...'], 'sub-ada') == (['figma_token'], 'sub-ada')
E     
E     At index 0 diff: ['figma_token', 'github_token'] != ['figma_token']
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_design_objects_workspace.py::test_a_workspace_admin_saves_the_workspaces_own_tokens_only
============================== 1 failed in 1.25s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_design_objects_workspace.py::test_a_workspace_admin_saves_the_workspaces_own_tokens_only
============================== 1 passed in 1.23s ===============================
```

```
============================== 1 passed in 1.23s ===============================
```

```
============================== 1 passed in 1.21s ===============================
```

## Reasons

- **tests_item**: A's admin saving a Figma token (trimmed) and clearing GitHub stores exactly `{figma_token}` in A's parameter, leaves B's as it was, answers which are set, and writes one `design_tool_tokens` row in A's audit naming Ada and the one field changed, never the value (none in B's).
- **real_path**: the settings Lambda's own routes and `_reference_deps` through its Powertools app (the company-context world: workspaces A and B, the settings and workspaces tables, the raw bucket and SSM in moto), with the handler's own scope, gate, tokens read and save (`shared/workspace_credentials.py`) and audit put. The deployment's secret is replaced by a `pytest.fail` so any read or write of it fails the test. The seam's `RESOLVE` is set on by the test, as the flip will set it.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected keys, statuses and audit fields are the test's literals or objects and rows read back from moto, not values the handler computed.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/api/test/` under the testpaths, with no skip mark.
