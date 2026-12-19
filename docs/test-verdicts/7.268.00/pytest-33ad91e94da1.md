---
item: 7.268.00
test: voc-datalake/lambda/shared/test/test_workspace_stored_context.py::test_a_member_of_an_active_workspace_gets_their_stored_role
digest: 4b9534dfc52f6cf0b997c20f6cda61f517bf770e794d214ebe7a6a7c5a21fe5b
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: e25cf614918ad899bc071cee3ad20432c762d71a
tree: c3c8540fc1306be5483958bff5eed7c0f6b85998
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_workspace_stored_context.py::test_a_member_of_an_active_workspace_gets_their_stored_role
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at e9a8a54db, the carry's base.

## Break

The context's role is always admin, not the stored one.

```diff
diff --git a/voc-datalake/lambda/shared/workspace.py b/voc-datalake/lambda/shared/workspace.py
--- a/voc-datalake/lambda/shared/workspace.py
+++ b/voc-datalake/lambda/shared/workspace.py
@@ -245,7 +245,7 @@
     role = stored_role(table, ws, sub)
     if role is None or not is_active(table, ws):
         return None
-    return WorkspaceContext(ws=ws, role=role, name='', slug='', platform_admin=False, sub=sub)
+    return WorkspaceContext(ws=ws, role='admin', name='', slug='', platform_admin=False, sub=sub)
 
 
 def is_active(table: Any, ws: str) -> bool:
```

## Red

```
_________ test_a_member_of_an_active_workspace_gets_their_stored_role __________
<scratch>/voc-datalake/lambda/shared/test/test_workspace_stored_context.py:34: in test_a_member_of_an_active_workspace_gets_their_stored_role
    assert context == WorkspaceContext(ws=WS, role='viewer', name='', slug='', platform_admin=False, sub=MEMBER)
E   AssertionError: assert WorkspaceCont...ember_role='') == WorkspaceCont...ember_role='')
E     
E     Omitting 6 identical items, use -vv to show
E     Differing attributes:
E     ['role']
E     
E     Drill down into differing attribute role:
E       role: 'admin' != 'viewer'
E       - viewer
E       + admin
FAILED <scratch>/voc-datalake/lambda/shared/test/test_workspace_stored_context.py::test_a_member_of_an_active_workspace_gets_their_stored_role
============================== 1 failed in 1.64s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_workspace_stored_context.py::test_a_member_of_an_active_workspace_gets_their_stored_role
============================== 1 passed in 1.61s ===============================
```

```
============================== 1 passed in 1.62s ===============================
```

```
============================== 1 passed in 1.65s ===============================
```

## Reasons

- **Tests the item.** A member of an active workspace gets their stored role.
- **Real path.** The real pin check (`shared/mcp_workspace_pin.py`), project gate, stored membership (`shared/workspace.py`), the token and consent routes and the MCP endpoint's status check, over the suite's in-memory tables and fake workspaces table (an AWS fault injected where a test says so); nothing of the rule under test mocked.
- **Not a tautology.** The expected answers, refusals, codes and reads are the test's literals over its own fixtures, not values computed.
- **Fails on the break.** With the break (the context's role is always admin, not the stored one), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/182 on voc-lead's carry of 3h-S9 (c969adb98 + 07107b78f) as 7.268.00 (tree 468f3c61, at e9a8a54db), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.268.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree c3c8540f at e25cf614918ad899bc071cee3ad20432c762d71a (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
