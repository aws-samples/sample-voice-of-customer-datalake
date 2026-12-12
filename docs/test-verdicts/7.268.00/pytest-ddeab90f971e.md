---
item: 7.268.00
test: voc-datalake/lambda/api/test/test_mcp_global_workspace_open.py::test_a_workspace_credentials_call_is_refused_while_its_workspace_is_not_active[unpinned-deleting]
digest: 6245529753bbcf970c0db0b37783d4669688495b3a6c91434360b44c1f786151
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: b9d92a780
tree: 045d780aac5427655dd56c08b290cf6c5fd4979c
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_mcp_global_workspace_open.py::test_a_workspace_credentials_call_is_refused_while_its_workspace_is_not_active[unpinned-deleting]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at e9a8a54db, the carry's base.

## Break

A tool call is not refused while the credential's workspace is not active. (Refitted at train 55 to `mcp_global_handler.py` as slice D left it: the same break of the same rule; only its context moved, the move's own refusal now sitting beside it.)

```diff
diff --git a/voc-datalake/lambda/api/mcp_global_handler.py b/voc-datalake/lambda/api/mcp_global_handler.py
--- a/voc-datalake/lambda/api/mcp_global_handler.py
+++ b/voc-datalake/lambda/api/mcp_global_handler.py
@@ -571,5 +571,2 @@
         raise ToolDenied(REFUSED_AFTER_THE_MOVE)
-    if not _workspace_open(row):
-        _log_workspace_not_open(row, tool.name)
-        raise ToolDenied(WORKSPACE_NOT_OPEN)
     if tool.needs_write_token and not gt.scope_allows_write(row.get('scope')):
```

## Red

```
_ test_a_workspace_credentials_call_is_refused_while_its_workspace_is_not_active[unpinned-deleting] _
<scratch>/voc-datalake/lambda/api/test/test_mcp_global_workspace_open.py:65: in test_a_workspace_credentials_call_is_refused_while_its_workspace_is_not_active
    with caplog.at_level(logging.WARNING), pytest.raises(h.ToolDenied) as refused:
                                           ^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   Failed: DID NOT RAISE ToolDenied
FAILED <scratch>/voc-datalake/lambda/api/test/test_mcp_global_workspace_open.py::test_a_workspace_credentials_call_is_refused_while_its_workspace_is_not_active[unpinned-deleting]
============================== 1 failed in 0.73s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_mcp_global_workspace_open.py::test_a_workspace_credentials_call_is_refused_while_its_workspace_is_not_active[unpinned-deleting]
============================== 1 passed in 0.72s ===============================
```

```
============================== 1 passed in 0.70s ===============================
```

```
============================== 1 passed in 0.89s ===============================
```

## Reasons

- **Tests the item.** A workspace credentials call is refused while its workspace is not active.
- **Real path.** The real pin check (`shared/mcp_workspace_pin.py`), project gate, stored membership (`shared/workspace.py`), the token and consent routes and the MCP endpoint's status check, over the suite's in-memory tables and fake workspaces table (an AWS fault injected where a test says so); nothing of the rule under test mocked.
- **Not a tautology.** The expected answers, refusals, codes and reads are the test's literals over its own fixtures, not values computed.
- **Fails on the break.** With the break (a tool call is not refused while the credential's workspace is not active), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/182 on voc-lead's carry of 3h-S9 (c969adb98 + 07107b78f) as 7.268.00 (tree 468f3c61, at e9a8a54db), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.268.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree 045d780a at b9d92a780 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
