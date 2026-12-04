---
item: 7.268.00
test: voc-datalake/lambda/shared/test/test_workspace_stored_context.py::test_a_member_of_a_workspace_that_is_not_active_gets_none[deleting]
digest: a466c82bcff590fc119d4519e70d7e63ca33cfbac5aa87bf6d05d8ed4deb47ff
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_workspace_stored_context.py::test_a_member_of_a_workspace_that_is_not_active_gets_none[deleting]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at e9a8a54db, the carry's base.

## Break

A member of a workspace that is not active still gets a context.

```diff
diff --git a/voc-datalake/lambda/shared/workspace.py b/voc-datalake/lambda/shared/workspace.py
--- a/voc-datalake/lambda/shared/workspace.py
+++ b/voc-datalake/lambda/shared/workspace.py
@@ -234,7 +234,7 @@
     (shared/request_workspace.py ``current_context``). No platform admin's entry, and no name or slug, which a caller
     never shows."""
     role = stored_role(table, ws, sub)
-    if role is None or not is_active(table, ws):
+    if role is None:
         return None
     return WorkspaceContext(ws=ws, role=role, name='', slug='', platform_admin=False, sub=sub)
 
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_workspace_stored_context.py F       [100%]
voc-datalake/lambda/shared/test/test_workspace_stored_context.py:53: in test_a_member_of_a_workspace_that_is_not_active_gets_none
E   AssertionError: assert WorkspaceContext(ws='ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8', role='viewer', name='', slug='', platform_admin=False, sub='sub-member', member_role='') is None
E    +  where WorkspaceContext(ws='ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8', role='viewer', name='', slug='', platform_admin=False, sub='sub-member', member_role='') = stored_context(<MagicMock id='247092266669728'>, 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8', 'sub-member')
FAILED voc-datalake/lambda/shared/test/test_workspace_stored_context.py::test_a_member_of_a_workspace_that_is_not_active_gets_none[deleting]
========================= 1 failed, 1 warning in 0.48s =========================
```

## Green

After `workspace.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_workspace_stored_context.py .       [100%]
========================= 1 passed, 1 warning in 0.45s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_workspace_stored_context.py .       [100%]
========================= 1 passed, 1 warning in 0.45s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_workspace_stored_context.py .       [100%]
========================= 1 passed, 1 warning in 0.45s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A member of a workspace that is not active gets none.
- **Real path.** The real pin check (`shared/mcp_workspace_pin.py`), project gate, stored membership (`shared/workspace.py`), the token and consent routes and the MCP endpoint's status check, over the suite's in-memory tables and fake workspaces table (an AWS fault injected where a test says so); nothing of the rule under test mocked.
- **Not a tautology.** The expected answers, refusals, codes and reads are the test's literals over its own fixtures, not values computed.
- **Fails on the break.** With the break (a member of a workspace that is not active still gets a context), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/182 on voc-lead's carry of 3h-S9 (c969adb98 + 07107b78f) as 7.268.00 (tree 468f3c61, at e9a8a54db), the first record of this test: the Break, Red and Green above are this run's.
