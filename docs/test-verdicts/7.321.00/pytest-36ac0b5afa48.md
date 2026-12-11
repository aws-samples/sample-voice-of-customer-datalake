---
item: 7.321.00
test: voc-datalake/lambda/shared/test/test_workspace_credentials_properties.py::test_a_workspaces_design_tool_tokens_are_its_own_and_never_a_plugins
digest: cfa4d5db60b61c10db249700763aa30fe8c97728f76c9e9e3de7a4eb234b0bb5
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-i/author
sha: 688a5a0a4
tree: a543effef35e2650fe5631fe1cc747d900fbf677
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_workspace_credentials_properties.py::test_a_workspaces_design_tool_tokens_are_its_own_and_never_a_plugins
```

Every run below is this command, run from the root of a scratch tree checked out at c92ac348a (the author's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

A save of the design-tool tokens writes even when nothing changed. (Refitted at train 47's (A), 688a5a0a4: save_design_tools now names its label DESIGN_TOOLS_CREDENTIALS instead of 'design-tool'; its unchanged-values early return is removed as before.) In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/workspace_credentials.py
+++ b/voc-datalake/lambda/shared/workspace_credentials.py
@@ -134,3 +134,1 @@
-    if dict(values) == dict(stored):
-        return
-    value = checked_credentials(DESIGN_TOOLS_CREDENTIALS, values)
+    value = checked_credentials(DESIGN_TOOLS_CREDENTIALS, values)
```

## Red

```
_____ test_a_workspaces_design_tool_tokens_are_its_own_and_never_a_plugins _____
<scratch>/voc-datalake/lambda/shared/test/test_workspace_credentials_properties.py:99: in test_a_workspaces_design_tool_tokens_are_its_own_and_never_a_plugins
    @given(PARAMETER_PREFIXES, two_workspace_ids(), PLUGIN_IDS, TOKENS, TOKENS)
                   ^^^
<scratch>/voc-datalake/lambda/shared/test/test_workspace_credentials_properties.py:109: in test_a_workspaces_design_tool_tokens_are_its_own_and_never_a_plugins
    assert [json.loads(put['Value']) for put in tool_puts] == [
E   assert [{}, {}] == []
E     
E     Left contains 2 more items, first extra item: {}
E     Use -v to get more diff
E   Falsifying example: test_a_workspaces_design_tool_tokens_are_its_own_and_never_a_plugins(
E       # The test sometimes passed when commented parts were varied together.
E       prefix='/0',  # or any other generated value
E       pair=('ws_01000000000000000000000000',
E        'ws_00000000000000000000000000'),  # or any other generated value
E       plugin='0',  # or any other generated value
E       first={},
E       second={},  # or any other generated value
E   )
E   
E   You can reproduce this example by temporarily adding @reproduce_failure('6.135.0', b'AXicY2w0YHBkmGlogAMwOLI4AhU0GjgyMDAAAMcYB/c=') as a decorator on your test case
FAILED <scratch>/voc-datalake/lambda/shared/test/test_workspace_credentials_properties.py::test_a_workspaces_design_tool_tokens_are_its_own_and_never_a_plugins
============================== 1 failed in 3.60s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_workspace_credentials_properties.py::test_a_workspaces_design_tool_tokens_are_its_own_and_never_a_plugins
============================== 1 passed in 0.79s ===============================
```

```
============================== 1 passed in 1.00s ===============================
```

```
============================== 1 passed in 0.78s ===============================
```

## Reasons

- **tests_item**: for any prefix, two workspaces, a plugin and two token sets (Hypothesis): the tokens read back from their own name only, under the credentials path but never a plugin's name; a save that changes nothing writes nothing; every write is a SecureString under the key; the other workspace reads none; the plugins' listing shows only the plugin.
- **real_path**: `shared/workspace_credentials.py`'s own `read_design_tools`, `save_design_tools`, `save_credentials` and `read_workspace`, and `workspace_ids.py`'s names, on an in-memory SSM fake whose `put_parameter` and paginated listing behave as SSM's (an empty page without `Parameters`, as boto3 may hand it back).
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected names, writes and readings are the test's own computations from its generated inputs (the puts a save should make, the other workspace's empty read), and the fake's records, not values the code under test computed.
- **stable_3x**: three green runs, each alone. Hypothesis's examples are drawn under the suite's pinned profile; no clock, sleep or network.
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark (the suite's Hypothesis profile, `PROPERTY`).
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
