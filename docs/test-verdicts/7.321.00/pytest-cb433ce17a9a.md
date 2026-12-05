---
item: 7.321.00
test: voc-datalake/lambda/api/test/test_design_objects_workspace.py::test_a_workspace_admin_saves_the_workspaces_own_tokens_only
digest: 7a7ea5c4209288b001bd3fc0f522c27334846beb325b2be453e9bdecefc8eb2c
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-i/author
sha: 4346cfeeda48c35478e65ac259bfc09d0c5d05ab
tree: 4034be6836e93bdde0a79e1838789f149f58a2bf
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
diff --git a/voc-datalake/lambda/api/settings_handler.py b/voc-datalake/lambda/api/settings_handler.py
index d103004dd..30e820729 100644
--- a/voc-datalake/lambda/api/settings_handler.py
+++ b/voc-datalake/lambda/api/settings_handler.py
@@ -1607,7 +1607,7 @@ def _save_workspace_tokens(workspace: WorkspaceScope, body: dict) -> dict:
             # a retry repeats, row and write (a row may name a change that a failed write did not make).
             checked_credentials('design-tool', tokens)
             _record_in_workspace(workspace, TOKENS_CHANGE_KIND,
-                                 {'actor': actor_from_event(app.current_event.raw_event), 'fields': changed})
+                                 {'actor': actor_from_event(app.current_event.raw_event), 'fields': sorted(INTEGRATION_FIELDS)})
         save_design_tools(ssm, prefix, workspace.ws, stored=stored, values=tokens, key_id=key_id)
     except (ClientError, BotoCoreError, MalformedCredentials) as e:
         logger.exception("A workspace's design-tool tokens could not be saved")
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_________ test_a_workspace_admin_saves_the_workspaces_own_tokens_only __________
voc-datalake/lambda/api/test/test_design_objects_workspace.py:566: in test_a_workspace_admin_saves_the_workspaces_own_tokens_only
    assert (audit['fields'], audit['actor']['sub']) == (['figma_token'], 'sub-ada')
E   AssertionError: assert (['figma_toke...'], 'sub-ada') == (['figma_token'], 'sub-ada')
E     
E     At index 0 diff: ['figma_token', 'github_token'] != ['figma_token']
E     Use -v to get more diff
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"put_design_integrations_route:1584","message":"Design integrations updated","timestamp":"2026-12-05 12:00:01,017+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='280597322932176'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='280597322932512'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='280597322932848'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='280597322933184'>","fields":["figma_token","github_token"],"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-05 12:00:01,018+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='280597322932176'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='280597322932848'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='280597322933184'>","cpu_ms":24.2,"wall_ms":24.2,"cpu_pct_of_allocation":691.0,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"_aws":{"Timestamp":1796472001019,"CloudWatchMetrics":[{"Namespace":"VoC","Dimensions":[["function_name","service"]],"Metrics":[{"Name":"ColdStart","Unit":"Count"}]}]},"function_name":"<MagicMock name='mock.lambda_context.function_name' id='280597322932176'>","service":"test-voc-api","ColdStart":[1.0]}
------------------------------ Captured log call -------------------------------
INFO     test-voc-api:settings_handler.py:1584 Design integrations updated
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_design_objects_workspace.py::test_a_workspace_admin_saves_the_workspaces_own_tokens_only
============================== 1 failed in 1.14s ===============================
```

## Green

Three runs after restoring (`cmp` equal), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_design_objects_workspace.py .          [100%]

============================== 1 passed in 1.10s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_design_objects_workspace.py .          [100%]

============================== 1 passed in 1.10s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_design_objects_workspace.py .          [100%]

============================== 1 passed in 1.09s ===============================
```

## Reasons

- **tests_item**: A's admin saving a Figma token (trimmed) and clearing GitHub stores exactly `{figma_token}` in A's parameter, leaves B's as it was, answers which are set, and writes one `design_tool_tokens` row in A's audit naming Ada and the one field changed, never the value (none in B's).
- **real_path**: the settings Lambda's own routes and `_reference_deps` through its Powertools app (the company-context world: workspaces A and B, the settings and workspaces tables, the raw bucket and SSM in moto), with the handler's own scope, gate, tokens read and save (`shared/workspace_credentials.py`) and audit put. The deployment's secret is replaced by a `pytest.fail` so any read or write of it fails the test. The seam's `RESOLVE` is set on by the test, as the flip will set it.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected keys, statuses and audit fields are the test's literals or objects and rows read back from moto, not values the handler computed.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/api/test/` under the testpaths, with no skip mark.
- **Re-recorded** by voc-eval3/1: on train 4 (4346cfeed): 7.341.00 (voc-mp-i's follow-ups 2) changed this test's file (its cases, helpers and two fixed tests), so its digest moved; its assertions are unchanged. 7.341.00 rewrote the code around the recorded break, so the same change was made again on today's code; the diff above is that one. The Break above is the recorded one, replayed; the Red and Green above are this run's.
