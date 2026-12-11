---
item: 7.268.00
test: voc-datalake/lambda/api/test/test_mcp_credential_pin_routes.py::test_before_the_flip_a_token_minted_in_a_workspace_pins_a_deployment_project_as_before
digest: 1dc2dc5c2aee972ae35b87c927b29d0e7118d2099f41259e56a736254b942b8e
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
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
_ test_before_the_flip_a_token_minted_in_a_workspace_pins_a_deployment_project_as_before _
<scratch>/voc-datalake/lambda/api/test/test_mcp_credential_pin_routes.py:76: in test_before_the_flip_a_token_minted_in_a_workspace_pins_a_deployment_project_as_before
    assert status == 200, minted
E   AssertionError: {'success': False, 'error': 'That project is not in this workspace: make the credential where the project is, or pin a project of this workspace', 'code': 'pin_elsewhere'}
E   assert 400 == 200
FAILED <scratch>/voc-datalake/lambda/api/test/test_mcp_credential_pin_routes.py::test_before_the_flip_a_token_minted_in_a_workspace_pins_a_deployment_project_as_before
============================== 1 failed in 0.85s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_mcp_credential_pin_routes.py::test_before_the_flip_a_token_minted_in_a_workspace_pins_a_deployment_project_as_before
============================== 1 passed in 0.81s ===============================
```

```
============================== 1 passed in 0.99s ===============================
```

```
============================== 1 passed in 0.81s ===============================
```

## Reasons

- **Tests the item.** Before the flip a token minted in a workspace pins a deployment project as before.
- **Real path.** The real pin check (`shared/mcp_workspace_pin.py`), project gate, stored membership (`shared/workspace.py`), the token and consent routes and the MCP endpoint's status check, over the suite's in-memory tables and fake workspaces table (an AWS fault injected where a test says so); nothing of the rule under test mocked.
- **Not a tautology.** The expected answers, refusals, codes and reads are the test's literals over its own fixtures, not values computed.
- **Fails on the break.** With the break (a workspace credential's pin is checked in its workspace before the flip too), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/182 on voc-lead's carry of 3h-S9 (c969adb98 + 07107b78f) as 7.268.00 (tree 468f3c61, at e9a8a54db), the first record of this test: the Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.268.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
