---
item: 7.268.00
test: voc-datalake/lambda/api/test/test_mcp_credential_pin_routes.py::test_a_deployment_project_its_maker_cannot_view_is_the_one_404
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_mcp_credential_pin_routes.py::test_a_deployment_project_its_maker_cannot_view_is_the_one_404
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at e9a8a54db, the carry's base.

## Break

A deployment project is said to live elsewhere without checking its maker can view it.

```diff
diff --git a/voc-datalake/lambda/shared/mcp_workspace_pin.py b/voc-datalake/lambda/shared/mcp_workspace_pin.py
--- a/voc-datalake/lambda/shared/mcp_workspace_pin.py
+++ b/voc-datalake/lambda/shared/mcp_workspace_pin.py
@@ -109,9 +109,7 @@
         return False  # it is here, and the gate refused it here
     try:
         if lives is None:
-            project_gate.require_viewable_pin(
-                table, project_id, caller,
-                workspace=None, membership=None)  # deployment: the pin's project lives in the deployment
+            pass
             return True
         there = current_context(lives.ws, caller.subject)
         if there is None:
```

## Red

```
________ test_a_deployment_project_its_maker_cannot_view_is_the_one_404 ________
<scratch>/voc-datalake/lambda/api/test/test_mcp_credential_pin_routes.py:94: in test_a_deployment_project_its_maker_cannot_view_is_the_one_404
    assert (hidden[0], hidden[1]['error'], hidden[1]['code']) == (404, 'Project not found', 'pin_not_found')
E   AssertionError: assert (400, 'That p...in_elsewhere') == (404, 'Projec...in_not_found')
E     
E     At index 0 diff: 400 != 404
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_mcp_credential_pin_routes.py::test_a_deployment_project_its_maker_cannot_view_is_the_one_404
============================== 1 failed in 0.86s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_mcp_credential_pin_routes.py::test_a_deployment_project_its_maker_cannot_view_is_the_one_404
============================== 1 passed in 0.83s ===============================
```

```
============================== 1 passed in 0.82s ===============================
```

```
============================== 1 passed in 1.01s ===============================
```

## Reasons

- **Tests the item.** A deployment project its maker cannot view is the one 404.
- **Real path.** The real pin check (`shared/mcp_workspace_pin.py`), project gate, stored membership (`shared/workspace.py`), the token and consent routes and the MCP endpoint's status check, over the suite's in-memory tables and fake workspaces table (an AWS fault injected where a test says so); nothing of the rule under test mocked.
- **Not a tautology.** The expected answers, refusals, codes and reads are the test's literals over its own fixtures, not values computed.
- **Fails on the break.** With the break (a deployment project is said to live elsewhere without checking its maker can view it), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/182 on voc-lead's carry of 3h-S9 (c969adb98 + 07107b78f) as 7.268.00 (tree 468f3c61, at e9a8a54db), the first record of this test: the Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.268.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
