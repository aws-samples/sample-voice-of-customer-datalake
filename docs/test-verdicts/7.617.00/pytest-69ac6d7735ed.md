---
item: 7.617.00
test: voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py::TestTheRegistrysWalk::test_a_deleting_workspaces_pass_reads_and_writes_none_of_its_agents_even_with_a_lock_to_heal
digest: 6cd8fca06c936eb6ca3acca9a44942a35b37f004eac2dcc4d44fee68e03b2d30
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g
sha: eaeea185b425572277176c6412ff06af17de49af
tree: 08b1f94e29f76ead8d0cd71dd8469cccf83bfb38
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py::TestTheRegistrysWalk::test_a_deleting_workspaces_pass_reads_and_writes_none_of_its_agents_even_with_a_lock_to_heal
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (eaeea185b with voc-lead's fixes and the 23:28, 00:22 and 01:23 fixes applied, unstaged) at eaeea185b425572277176c6412ff06af17de49af (tree 08b1f94e), the gate's own pinned command. The author's tree was not edited.

## Break

The registry's walk no longer skips a workspace that is not active: a deleting workspace gets its pass (its agents listed, a stale lock healed) and nothing is counted. In the scratch tree:

```diff
--- a/voc-datalake/lambda/agents/heartbeat/handler.py
+++ b/voc-datalake/lambda/agents/heartbeat/handler.py
@@ -699,1 +699,1 @@
-            if not is_live_workspace(ws, WORKSPACE_STATUS_UNREAD):
+            if False:
```

## Red

```
_ TestTheRegistrysWalk.test_a_deleting_workspaces_pass_reads_and_writes_none_of_its_agents_even_with_a_lock_to_heal _
<scratch>/voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py:306: in test_a_deleting_workspaces_pass_reads_and_writes_none_of_its_agents_even_with_a_lock_to_heal
    assert (WS in listed, OTHER in listed, outcomes.get('workspaces_not_active')) == (False, True, 1)
E   assert (True, True, None) == (False, True, 1)
E     
E     At index 0 diff: True != False
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py::TestTheRegistrysWalk::test_a_deleting_workspaces_pass_reads_and_writes_none_of_its_agents_even_with_a_lock_to_heal
============================== 1 failed in 1.64s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py::TestTheRegistrysWalk::test_a_deleting_workspaces_pass_reads_and_writes_none_of_its_agents_even_with_a_lock_to_heal
============================== 1 passed in 1.59s ===============================
```

```
============================== 1 passed in 1.60s ===============================
```

```
============================== 1 passed in 1.62s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.617.00 (a workspace's product agents run in it)'s rules, the one the break above breaks (the registry's walk no longer skips a workspace that is not active: a deleting workspace gets its pass (its agents listed, a stale lock healed) and nothing is counted).
- **real_path**: it drives the product's own code (handler.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree 08b1f94e at eaeea185b425572277176c6412ff06af17de49af (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
