---
item: 7.618.00
test: voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py::TestTheRegistrysWalk::test_a_workspace_cut_short_mid_pass_is_where_the_next_tick_starts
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



## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py::TestTheRegistrysWalk::test_a_workspace_cut_short_mid_pass_is_where_the_next_tick_starts
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (0e0dec2a1 with voc-mp-d's seven, voc-mp-g's resume-mark pin, frame wait, cursor v3 and engineering reads fix, and voc-mp-e's S1 applied) at 0e0dec2a1a08758359667afb74b4ccca69b7b499 (tree 15c13dce), the gate's own pinned command. The author's tree was not edited.

## Break

A pass cut short by the time budget is treated as finished: the cursor goes to the next workspace (the review's bug), nothing is counted left, and the walk goes on. In the scratch tree:

```diff
--- a/voc-datalake/lambda/agents/heartbeat/handler.py
+++ b/voc-datalake/lambda/agents/heartbeat/handler.py
@@ -706,4 +706,1 @@
-            if passed.cut_short:
-                agents_on.save_cursor(table, ws)
-                outcomes['workspaces_left'] = outcomes.get('workspaces_left', 0) + 1
-                return
+            pass
```

## Red

```
_ TestTheRegistrysWalk.test_a_workspace_cut_short_mid_pass_is_where_the_next_tick_starts _
<scratch>/voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py:432: in test_a_workspace_cut_short_mid_pass_is_where_the_next_tick_starts
    assert agents_on.listed(env.agents)[1] == WS
E   AssertionError: assert 'ws_01JD8X6V3...5R7T9W2M4N6PB' == 'ws_01JD8X6V3...5R7T9W2M4N6PA'
E     
E     - ws_01JD8X6V3KQ0Z5R7T9W2M4N6PA
E     ?                             ^
E     + ws_01JD8X6V3KQ0Z5R7T9W2M4N6PB
E     ?                             ^
FAILED <scratch>/voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py::TestTheRegistrysWalk::test_a_workspace_cut_short_mid_pass_is_where_the_next_tick_starts
============================== 1 failed in 1.61s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py::TestTheRegistrysWalk::test_a_workspace_cut_short_mid_pass_is_where_the_next_tick_starts
============================== 1 passed in 1.66s ===============================
```

```
============================== 1 passed in 1.90s ===============================
```

```
============================== 1 passed in 1.77s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.618.00 (the heartbeat's registry walk and an engineering agent's reads in its pass)'s rules, the one the break above breaks (a pass cut short by the time budget is treated as finished: the cursor goes to the next workspace (the review's bug), nothing is counted left, and the walk goes on).
- **real_path**: it drives the product's own code (handler.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree b604a50a at d127bfa7cfe6f8d85747997b9885d2978e8e367a (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
