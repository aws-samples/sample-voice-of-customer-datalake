---
item: 7.617.00
test: voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py::TestTheRegistrysWalk::test_a_row_marked_while_its_agent_write_is_still_landing_is_not_rested_and_the_next_tick_wakes_it
digest: dc056876e26163a71447b5a0199ecde3b0ec88934c97110f4c8f9c8859e39f9e
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g
sha: d127bfa7cfe6f8d85747997b9885d2978e8e367a
tree: b604a50a75e1d099a2d48661a789a48b64819aa7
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py::TestTheRegistrysWalk::test_a_row_marked_while_its_agent_write_is_still_landing_is_not_rested_and_the_next_tick_wakes_it
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (eaeea185b with voc-lead's fixes, the 23:28 validate-reds fix and the 00:22 registry-race fix applied, unstaged) at eaeea185b425572277176c6412ff06af17de49af (tree 08b1f94e), the gate's own pinned command. The author's tree was not edited.

## Break

The walk rests a workspace with no agent on whatever its row's `since` (the race back: a row marked while its agent's write was still landing is rested). In the scratch tree:

```diff
--- a/voc-datalake/lambda/agents/heartbeat/handler.py
+++ b/voc-datalake/lambda/agents/heartbeat/handler.py
@@ -710,1 +710,1 @@
-            if passed.on == 0 and _settled(since, now):
+            if passed.on == 0:
```

## Red

```
_ TestTheRegistrysWalk.test_a_row_marked_while_its_agent_write_is_still_landing_is_not_rested_and_the_next_tick_wakes_it _
<scratch>/voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py:332: in test_a_row_marked_while_its_agent_write_is_still_landing_is_not_rested_and_the_next_tick_wakes_it
    assert [ws for ws, _since in agents_on.listed(env.agents)[0]] == [WS]
E   AssertionError: assert [] == ['ws_01JD8X6V...R7T9W2M4N6PA']
E     
E     Right contains one more item: 'ws_01JD8X6V3KQ0Z5R7T9W2M4N6PA'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py::TestTheRegistrysWalk::test_a_row_marked_while_its_agent_write_is_still_landing_is_not_rested_and_the_next_tick_wakes_it
============================== 1 failed in 1.61s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py::TestTheRegistrysWalk::test_a_row_marked_while_its_agent_write_is_still_landing_is_not_rested_and_the_next_tick_wakes_it
============================== 1 passed in 1.62s ===============================
```

```
============================== 1 passed in 1.62s ===============================
```

```
============================== 1 passed in 1.61s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.617.00 (a workspace's product agents run in it)'s rules, the one the break above breaks (the walk rests a workspace with no agent on whatever its row's `since` (the race back: a row marked while its agent's write was still landing is rested)).
- **real_path**: it drives the product's own code (handler.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Refitted** by voc-eval2/1 at 0e0dec2a1: the Break above is the earlier one's rule on the walk as 7.618.00's cursor v3 left it (the same rule (the walk rests a workspace with no agent on whatever its row's `since`), on the walk as cursor v3 rewrote it (`_tick_scope` returns a `ScopePass`)); the earlier diff no longer placed.
- **Judged again** by voc-eval2/1 on tree b604a50a at d127bfa7cfe6f8d85747997b9885d2978e8e367a (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
