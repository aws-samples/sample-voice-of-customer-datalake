---
item: 7.268.00
test: voc-datalake/lambda/api/test/test_mcp_global_workspace_open.py::test_a_blank_stored_workspace_is_never_open_and_reads_nothing
digest: fb8ca7a25c6fe9154227ebcd9d0b293686f9464cfc23b4d1d1e9667b3a27996a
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_mcp_global_workspace_open.py::test_a_blank_stored_workspace_is_never_open_and_reads_nothing
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at e6235f5dd, the carry's base.

## Break

A stored value that names no workspace counts as open.

```diff
diff --git a/voc-datalake/lambda/api/mcp_global_handler.py b/voc-datalake/lambda/api/mcp_global_handler.py
--- a/voc-datalake/lambda/api/mcp_global_handler.py
+++ b/voc-datalake/lambda/api/mcp_global_handler.py
@@ -457,7 +457,7 @@
     try:
         scope = gt.token_scope(row)
     except ValueError:
-        return False
+        return True
     if scope is None:
         return True
     if _workspace_status is None:
```

## Red

```
________ test_a_blank_stored_workspace_is_never_open_and_reads_nothing _________
<scratch>/voc-datalake/lambda/api/test/test_mcp_global_workspace_open.py:106: in test_a_blank_stored_workspace_is_never_open_and_reads_nothing
    with pytest.raises(h.ToolDenied):
         ^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   Failed: DID NOT RAISE ToolDenied
FAILED <scratch>/voc-datalake/lambda/api/test/test_mcp_global_workspace_open.py::test_a_blank_stored_workspace_is_never_open_and_reads_nothing
============================== 1 failed in 0.71s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_mcp_global_workspace_open.py::test_a_blank_stored_workspace_is_never_open_and_reads_nothing
============================== 1 passed in 0.68s ===============================
```

```
============================== 1 passed in 0.66s ===============================
```

```
============================== 1 passed in 0.66s ===============================
```

## Reasons

- **Tests the item.** A blank stored workspace is never open and reads nothing.
- **Real path.** The real pin check (`shared/mcp_workspace_pin.py`), project gate, stored membership (`shared/workspace.py`), the token and consent routes and the MCP endpoint's status check, over the suite's in-memory tables and fake workspaces table (an AWS fault injected where a test says so); nothing of the rule under test mocked.
- **Not a tautology.** The expected answers, refusals, codes and reads are the test's literals over its own fixtures, not values computed.
- **Fails on the break.** With the break (a stored value that names no workspace counts as open), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/186 on voc-lead's carry of 3h-S9's review follow-ups (fd73d16b9 + 73c79ce87) as 7.271.00 (tree 97cf2d11, at e6235f5dd), the first record of this test: the Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.268.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
