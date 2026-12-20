---
item: 7.617.00
test: voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py::TestTheRegistrysWalk::test_a_status_read_that_fails_fails_that_workspaces_pass_alone_and_keeps_its_row
digest: 77361ed68b4d48e961ca831137c80beabd08c53af715ebaeeeecd303bd62776e
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g
sha: 0e0dec2a1a08758359667afb74b4ccca69b7b499
tree: 15c13dce748602ac6a6f483aafdfccd747c4875f
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A workspace's product agents run in it, each run reading its own workspace and acting as its owner, woken by a registry of the workspaces with an agent on. Fable 5.2's price is read from the AWS Pric…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py::TestTheRegistrysWalk::test_a_status_read_that_fails_fails_that_workspaces_pass_alone_and_keeps_its_row
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (eaeea185b with voc-lead's fixes and the 23:28, 00:22, 01:23 and 02:05 patches applied, unstaged) at eaeea185b425572277176c6412ff06af17de49af (tree 08b1f94e), the gate's own pinned command. The author's tree was not edited.

## Break

A failed status read of one listed workspace ends the whole walk: the workspaces after it get no pass and nothing is counted as an error. In the scratch tree:

```diff
--- a/voc-datalake/lambda/agents/heartbeat/handler.py
+++ b/voc-datalake/lambda/agents/heartbeat/handler.py
@@ -702,1 +702,5 @@
-            if not is_live_workspace(ws, WORKSPACE_STATUS_UNREAD):
+            try:
+                live = is_live_workspace(ws, WORKSPACE_STATUS_UNREAD)
+            except (ApiError, ClientError, BotoCoreError):
+                return
+            if not live:
```

## Red

```
_ TestTheRegistrysWalk.test_a_status_read_that_fails_fails_that_workspaces_pass_alone_and_keeps_its_row _
<scratch>/voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py:374: in test_a_status_read_that_fails_fails_that_workspaces_pass_alone_and_keeps_its_row
    assert (outcomes.get('error'), WS in listed, OTHER in listed) == (1, False, True)
E   assert (None, False, False) == (1, False, True)
E     
E     At index 0 diff: None != 1
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py::TestTheRegistrysWalk::test_a_status_read_that_fails_fails_that_workspaces_pass_alone_and_keeps_its_row
============================== 1 failed in 1.68s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py::TestTheRegistrysWalk::test_a_status_read_that_fails_fails_that_workspaces_pass_alone_and_keeps_its_row
============================== 1 passed in 1.65s ===============================
```

```
============================== 1 passed in 1.58s ===============================
```

```
============================== 1 passed in 1.71s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.617.00 (a workspace's product agents run in it)'s rules, the one the break above breaks (a failed status read of one listed workspace ends the whole walk: the workspaces after it get no pass and nothing is counted as an error).
- **real_path**: it drives the product's own code (handler.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree 15c13dce at 0e0dec2a1a08758359667afb74b4ccca69b7b499 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
