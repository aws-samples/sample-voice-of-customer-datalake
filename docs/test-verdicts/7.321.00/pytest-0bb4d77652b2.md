---
item: 7.321.00
test: voc-datalake/lambda/api/test/test_design_objects_workspace.py::test_a_workspaces_worker_takes_its_own_tokens_never_the_deployments
digest: edcdcbc39569ad1eb7848bea55ee3c4d70ee59cd94fec0e4bf268ea27af1650b
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-i/author
sha: 688a5a0a4dc7564504f96338befcc35e1d51dfd1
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_design_objects_workspace.py::test_a_workspaces_worker_takes_its_own_tokens_never_the_deployments
```

Every run below is this command, run from the root of a scratch tree checked out at c92ac348a (the train's committed
tip, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

A workspace's reference reads get no tokens (7.313.00's rule put back). In the scratch tree:

```diff
diff --git a/voc-datalake/lambda/api/settings_handler.py b/voc-datalake/lambda/api/settings_handler.py
index d103004dd..17e1418fe 100644
--- a/voc-datalake/lambda/api/settings_handler.py
+++ b/voc-datalake/lambda/api/settings_handler.py
@@ -1544,7 +1544,7 @@ def _workspace_tokens(workspace: WorkspaceScope, *, strict: bool) -> dict:
 def _design_tokens(workspace: WorkspaceScope | None, *, strict: bool = False) -> dict:
     """The design-tool tokens of ``workspace``'s scope: the workspace's own (``strict`` for the worker, see
     ``_workspace_tokens``), or the deployment's secret, never the other's."""
-    return _read_integration_secret() if workspace is None else _workspace_tokens(workspace, strict=strict)
+    return _read_integration_secret() if workspace is None or strict is not None else _workspace_tokens(workspace, strict=strict)
 
 
 def _updated_tokens(stored: dict, body: dict) -> dict:
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_____ test_a_workspaces_worker_takes_its_own_tokens_never_the_deployments ______
voc-datalake/lambda/api/test/test_design_objects_workspace.py:440: in test_a_workspaces_worker_takes_its_own_tokens_never_the_deployments
    deps = settings_handler._reference_deps(WorkspaceScope(WS_A))
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
voc-datalake/lambda/api/settings_handler.py:2164: in _reference_deps
    secrets = _design_tokens(workspace)
              ^^^^^^^^^^^^^^^^^^^^^^^^^
voc-datalake/lambda/api/settings_handler.py:1548: in _design_tokens
    return _read_integration_secret() if workspace is None or strict is not None else _workspace_tokens(workspace, strict=strict)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^
voc-datalake/lambda/api/test/test_design_objects_workspace.py:552: in <lambda>
    lambda: pytest.fail("a workspace read the deployment's tokens"))
            ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   Failed: a workspace read the deployment's tokens
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_design_objects_workspace.py::test_a_workspaces_worker_takes_its_own_tokens_never_the_deployments
============================== 1 failed in 1.18s ===============================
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

============================== 1 passed in 1.13s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_design_objects_workspace.py .          [100%]

============================== 1 passed in 1.13s ===============================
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

- **tests_item**: A's reference worker is handed A's own tokens (never B's, never the deployment's secret, which fails the test if read) and A's scope.
- **real_path**: the settings worker's own `_reference_deps` (with `_design_tokens` and `_workspace_tokens`) in the company-context world (moto: SSM, the settings and workspaces tables).
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected keys, statuses and audit fields are the test's literals or objects and rows read back from moto, not values the handler computed.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/api/test/` under the testpaths, with no skip mark.
- **Re-recorded** by voc-eval3/1: on train 4 (4346cfeed): 7.341.00 (voc-mp-i's follow-ups 2) changed this test's file (its cases, helpers and two fixed tests), so its digest moved; its assertions are unchanged. 7.341.00 rewrote the code around the recorded break, so the same change was made again on today's code; the diff above is that one. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 28's frozen sha (f8fa1920e) with voc-lead's four landing fixes staged (tree b769940a): the entry moved with the train's edits to the files its test reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 32's frozen sha (07e3d7e4e, nothing staged): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 32's frozen sha (07e3d7e4e) with voc-lead's landing fixes staged (tree 5f4804ab): the entry moved with the staged test helper (cross_workspace_worlds.py, 04:44) its test loads The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 33's frozen sha (418943abe) with voc-lead's landing fix staged (tree 1dfa6384): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
