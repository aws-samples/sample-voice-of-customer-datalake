---
item: 7.268.00
test: voc-datalake/lambda/api/test/test_mcp_global_workspace_open.py::test_a_deployment_credential_reads_nothing_for_it[deployment-token-with-a-pin]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_mcp_global_workspace_open.py::test_a_deployment_credential_reads_nothing_for_it[deployment-token-with-a-pin]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at e9a8a54db, the carry's base.

## Break

A deployment credential's call reads a workspace's status (the default one's).

```diff
diff --git a/voc-datalake/lambda/api/mcp_global_handler.py b/voc-datalake/lambda/api/mcp_global_handler.py
--- a/voc-datalake/lambda/api/mcp_global_handler.py
+++ b/voc-datalake/lambda/api/mcp_global_handler.py
@@ -459,6 +459,7 @@
     except ValueError:
         return False
     if scope is None:
+        configured_table(get_workspaces_table(), 'Workspaces').get_item(Key={'pk': 'WS#default', 'sk': 'META'})
         return True
     if _workspace_status is None:
         _workspace_status = WorkspaceStatusCheck(configured_table(get_workspaces_table(), 'Workspaces'))
```

## Red

```
_ test_a_deployment_credential_reads_nothing_for_it[deployment-token-with-a-pin] _
<scratch>/voc-datalake/lambda/api/test/test_mcp_global_workspace_open.py:101: in test_a_deployment_credential_reads_nothing_for_it
    assert workspaces.reads == []
E   AssertionError: assert [{'pk': 'WS#d...'sk': 'META'}] == []
E     
E     Left contains one more item: {'pk': 'WS#default', 'sk': 'META'}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_mcp_global_workspace_open.py::test_a_deployment_credential_reads_nothing_for_it[deployment-token-with-a-pin]
============================== 1 failed in 0.74s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_mcp_global_workspace_open.py::test_a_deployment_credential_reads_nothing_for_it[deployment-token-with-a-pin]
============================== 1 passed in 0.69s ===============================
```

```
============================== 1 passed in 0.69s ===============================
```

```
============================== 1 passed in 0.68s ===============================
```

## Reasons

- **Tests the item.** A deployment credential reads nothing for it.
- **Real path.** The real pin check (`shared/mcp_workspace_pin.py`), project gate, stored membership (`shared/workspace.py`), the token and consent routes and the MCP endpoint's status check, over the suite's in-memory tables and fake workspaces table (an AWS fault injected where a test says so); nothing of the rule under test mocked.
- **Not a tautology.** The expected answers, refusals, codes and reads are the test's literals over its own fixtures, not values computed.
- **Fails on the break.** With the break (a deployment credential's call reads a workspace's status (the default one's)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/182 on voc-lead's carry of 3h-S9 (c969adb98 + 07107b78f) as 7.268.00 (tree 468f3c61, at e9a8a54db), the first record of this test: the Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.268.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
