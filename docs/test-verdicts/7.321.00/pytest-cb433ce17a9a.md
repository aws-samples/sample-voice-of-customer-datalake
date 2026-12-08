---
item: 7.321.00
test: voc-datalake/lambda/api/test/test_design_objects_workspace.py::test_a_workspace_admin_saves_the_workspaces_own_tokens_only
digest: 2284ee275c74c3d4b7f87f340b3a37cb9dd12268264ea356a1f9d5ff8a8554bf
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-i/author
sha: f8fa1920e872aa565bc8aa8138938853f5c78c25
tree: b769940adad37be8664bf7d749e78f6a89ff5747
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Company context per workspace, part 2b, its second slice: a workspace's own Figma and GitHub tokens, and its Figma references (no behaviour change with the projects' switch off).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_design_objects_workspace.py::test_a_workspace_admin_saves_the_workspaces_own_tokens_only
```

## Break

In `voc-datalake/lambda/api/settings_handler.py`, `{'actor': actor_from_event(app.current_event.raw_event), 'fields': changed})` became `{'actor': actor_from_event(app.current_event.raw_event), 'fields': sorted(INTEGRATION_FIELDS)})  # voc-eval3 break`. In my scratch tree at train 28's frozen sha (f8fa1920e, voc-mp-work's HEAD with voc-lead's four landing fixes staged, tree b769940a); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/api/settings_handler.py b/voc-datalake/lambda/api/settings_handler.py
index 997b510db..792b06141 100644
--- a/voc-datalake/lambda/api/settings_handler.py
+++ b/voc-datalake/lambda/api/settings_handler.py
@@ -1609,7 +1609,7 @@ def _save_workspace_tokens(workspace: WorkspaceScope, body: dict) -> dict:
             # a retry repeats, row and write (a row may name a change that a failed write did not make).
             checked_credentials(DESIGN_TOOLS_CREDENTIALS, tokens)
             _record_in_workspace(workspace, TOKENS_CHANGE_KIND,
-                                 {'actor': actor_from_event(app.current_event.raw_event), 'fields': changed})
+                                 {'actor': actor_from_event(app.current_event.raw_event), 'fields': sorted(INTEGRATION_FIELDS)})  # voc-eval3 break
         save_design_tools(ssm, prefix, workspace.ws, stored=stored, values=tokens, key_id=key_id)
     except (ClientError, BotoCoreError, MalformedCredentials) as e:
         logger.exception("A workspace's design-tool tokens could not be saved")
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_________ test_a_workspace_admin_saves_the_workspaces_own_tokens_only __________
voc-datalake/lambda/api/test/test_design_objects_workspace.py:566: in test_a_workspace_admin_saves_the_workspaces_own_tokens_only
    assert (audit['fields'], audit['actor']['sub']) == (['figma_token'], 'sub-ada')
E   AssertionError: assert (['figma_toke...'], 'sub-ada') == (['figma_token'], 'sub-ada')
E     
E     At index 0 diff: ['figma_token', 'github_token'] != ['figma_token']
E     Use -v to get more diff

FAILED voc-datalake/lambda/api/test/test_design_objects_workspace.py::test_a_workspace_admin_saves_the_workspaces_own_tokens_only
======================== 2 failed, 53 passed in 11.97s =========================
```

## Green

Three runs of the command above after restoring the file (`cmp` equal to the evaluated copy), one at a time.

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

============================== 1 passed in 1.12s ===============================
```

## Reasons

`test_a_workspace_admin_saves_the_workspaces_own_tokens_only`: as its name says. Real path: the settings API's design routes (api/settings_handler.py) through the handler over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 07:0x and 10:2x (12-08) lines and voc-eval's B2a in voc-lead.md) and run again here.
