---
item: 7.617.00
test: voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py::TestTheRegistrysWalk::test_out_of_time_the_tick_stops_at_a_workspace_and_the_next_starts_there
digest: 78227fb5b5b10fe86502b3aaf9f793b232b7be9667e9fcda67a95b63ec2a4693
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g
sha: 243444ff4c3751aeb0bdd501a5eb4e780fb693d0
tree: bdd6e0f86e8b77a439aa031a0ba17b4dc518d3d2
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item



## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py::TestTheRegistrysWalk::test_out_of_time_the_tick_stops_at_a_workspace_and_the_next_starts_there
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (243444ff4 with the readiness fix v2 and W1a applied, unstaged) at 243444ff4c3751aeb0bdd501a5eb4e780fb693d0 (tree bdd6e0f8), the gate's own pinned command. The author's tree was not edited.

## Break

The walk goes on past its time budget (no stop, no cursor saved). In the scratch tree:

```diff
--- a/voc-datalake/lambda/agents/heartbeat/handler.py
+++ b/voc-datalake/lambda/agents/heartbeat/handler.py
@@ -683,2 +683,2 @@
-        if context.get_remaining_time_in_millis() < TIME_RESERVE_MS:
-            agents_on.save_cursor(table, ws)
+        if False:
+            agents_on.save_cursor(table, ws)
```

## Red

```
_ TestTheRegistrysWalk.test_out_of_time_the_tick_stops_at_a_workspace_and_the_next_starts_there _
<scratch>/voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py:259: in test_out_of_time_the_tick_stops_at_a_workspace_and_the_next_starts_there
    assert hb.run_heartbeat(short, now=NOW)['outcomes'] == {'workspaces_left': 1}
E   AssertionError: assert {'out_of_time': 2} == {'workspaces_left': 1}
E     
E     Left contains 1 more item:
E     {'out_of_time': 2}
E     Right contains 1 more item:
E     {'workspaces_left': 1}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py::TestTheRegistrysWalk::test_out_of_time_the_tick_stops_at_a_workspace_and_the_next_starts_there
============================== 1 failed in 1.70s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py::TestTheRegistrysWalk::test_out_of_time_the_tick_stops_at_a_workspace_and_the_next_starts_there
============================== 1 passed in 1.74s ===============================
```

```
============================== 1 passed in 1.70s ===============================
```

```
============================== 1 passed in 1.67s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.617.00 (a workspace's product agents run in it)'s rules, the one the break above breaks (the walk goes on past its time budget (no stop, no cursor saved)).
- **real_path**: it drives the product's own code (handler.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree bdd6e0f8 at 243444ff4c3751aeb0bdd501a5eb4e780fb693d0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
