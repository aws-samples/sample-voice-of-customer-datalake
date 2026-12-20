---
item: 7.617.00
test: voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py::TestTheRegistrysWalk::test_a_paused_workspaces_row_rests_and_its_resume_wakes_the_agent_at_the_next_tick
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py::TestTheRegistrysWalk::test_a_paused_workspaces_row_rests_and_its_resume_wakes_the_agent_at_the_next_tick
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (eaeea185b with voc-lead's fixes and the 23:28, 00:22, 01:23, 02:05 and 02:39 patches applied, unstaged) at eaeea185b425572277176c6412ff06af17de49af (tree 08b1f94e), the gate's own pinned command. The author's tree was not edited.

## Break

A resume no longer puts its workspace's registry row: a workspace whose only agent on was paused stays rested, and the resumed agent is never woken. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/agents_store.py
+++ b/voc-datalake/lambda/shared/agents_store.py
@@ -985,2 +985,1 @@
-    if not paused:
-        _mark_on(table, {'enabled': True}, workspace, stamp)
+    pass
```

## Red

```
_ TestTheRegistrysWalk.test_a_paused_workspaces_row_rests_and_its_resume_wakes_the_agent_at_the_next_tick _
<scratch>/voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py:343: in test_a_paused_workspaces_row_rests_and_its_resume_wakes_the_agent_at_the_next_tick
    assert [ws for ws, _since in agents_on.listed(env.agents)[0]] == [WS]
E   AssertionError: assert [] == ['ws_01JD8X6V...R7T9W2M4N6PA']
E     
E     Right contains one more item: 'ws_01JD8X6V3KQ0Z5R7T9W2M4N6PA'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py::TestTheRegistrysWalk::test_a_paused_workspaces_row_rests_and_its_resume_wakes_the_agent_at_the_next_tick
============================== 1 failed in 1.69s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py::TestTheRegistrysWalk::test_a_paused_workspaces_row_rests_and_its_resume_wakes_the_agent_at_the_next_tick
============================== 1 passed in 1.62s ===============================
```

```
============================== 1 passed in 1.69s ===============================
```

```
============================== 1 passed in 1.62s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.617.00 (a workspace's product agents run in it)'s rules, the one the break above breaks (a resume no longer puts its workspace's registry row: a workspace whose only agent on was paused stays rested, and the resumed agent is never woken).
- **real_path**: it drives the product's own code (agents_store.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
