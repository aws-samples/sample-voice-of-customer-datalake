---
item: 7.268.00
test: voc-datalake/lambda/api/test/test_mcp_credential_pin_routes.py::test_before_the_flip_a_token_minted_in_a_workspace_pins_a_deployment_project_as_before
digest: 5f5ecaa6af8fb50a6720f86a912902a4fe694a45941e01f7b3a81abb45343168
verdict: ACCEPT
evaluator: voc-eval/182
author: voc-mp-d/author
sha: e9a8a54db
tree: 468f3c614cf8de25b1dfaae4a31a1420768a5867
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

An MCP credential made inside a workspace pins only a project of that workspace its maker can view, checked there with the resolved membership, once the projects flip takes effect (before it, in the deployment as before); a project that lives elsewhere is refused by name (`pin_elsewhere`) only for someone who can view it where it lives, otherwise the pin's one 404 (`pin_not_found`); a failed read is the route's own error; a workspace credential acts only while its workspace is active, the status read once per warm container and a failed read never a pass.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_mcp_credential_pin_routes.py::test_before_the_flip_a_token_minted_in_a_workspace_pins_a_deployment_project_as_before
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at e9a8a54db, the carry's base.

## Break

A workspace credential's pin is checked in its workspace before the flip too.

```diff
diff --git a/voc-datalake/lambda/shared/mcp_workspace_pin.py b/voc-datalake/lambda/shared/mcp_workspace_pin.py
--- a/voc-datalake/lambda/shared/mcp_workspace_pin.py
+++ b/voc-datalake/lambda/shared/mcp_workspace_pin.py
@@ -81,7 +81,7 @@
 
 def _require_pin(table: Any, project_id: object, caller: Caller, context: WorkspaceContext | None) -> str | None:
     """``require_pin`` before its 404 is marked as the pin's."""
-    if context is None or not project_request_scope.RESOLVE:
+    if context is None:
         # Outside any workspace, or before the flip (3h-S12: until then every project is the deployment's, and the
         # projects API lists only those inside a workspace too), the pin is the deployment's, as before 3h-S9.
         return project_gate.require_viewable_pin(
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_mcp_credential_pin_routes.py F         [100%]
voc-datalake/lambda/api/test/test_mcp_credential_pin_routes.py:76: in test_before_the_flip_a_token_minted_in_a_workspace_pins_a_deployment_project_as_before
E   AssertionError: {'success': False, 'error': 'That project is not in this workspace: make the credential where the project is, or pin a project of this workspace', 'code': 'pin_elsewhere'}
E   assert 400 == 200
FAILED voc-datalake/lambda/api/test/test_mcp_credential_pin_routes.py::test_before_the_flip_a_token_minted_in_a_workspace_pins_a_deployment_project_as_before
========================= 1 failed, 1 warning in 0.99s =========================
```

## Green

After `mcp_workspace_pin.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_mcp_credential_pin_routes.py .         [100%]
========================= 1 passed, 1 warning in 0.95s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_mcp_credential_pin_routes.py .         [100%]
========================= 1 passed, 1 warning in 0.94s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_mcp_credential_pin_routes.py .         [100%]
========================= 1 passed, 1 warning in 0.92s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Before the flip a token minted in a workspace pins a deployment project as before.
- **Real path.** The real pin check (`shared/mcp_workspace_pin.py`), project gate, stored membership (`shared/workspace.py`), the token and consent routes and the MCP endpoint's status check, over the suite's in-memory tables and fake workspaces table (an AWS fault injected where a test says so); nothing of the rule under test mocked.
- **Not a tautology.** The expected answers, refusals, codes and reads are the test's literals over its own fixtures, not values computed.
- **Fails on the break.** With the break (a workspace credential's pin is checked in its workspace before the flip too), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/182 on voc-lead's carry of 3h-S9 (c969adb98 + 07107b78f) as 7.268.00 (tree 468f3c61, at e9a8a54db), the first record of this test: the Break, Red and Green above are this run's.
