---
item: 7.619.00
test: voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py::TestTheRegistrysWalk::test_a_stray_engineering_agent_in_a_workspace_is_skipped_named_and_never_readied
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py::TestTheRegistrysWalk::test_a_stray_engineering_agent_in_a_workspace_is_skipped_named_and_never_readied
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (d127bfa7c with voc-mp-d's two 7.619.00 hand-overs and voc-mp-g's exact-grants hand-over and engineering cases applied, unstaged) at d127bfa7cfe6f8d85747997b9885d2978e8e367a (tree b604a50a), the gate's own pinned command. The author's tree was not edited.

## Break

A stray engineering agent in a workspace is skipped without its skip written to its row. In the scratch tree:

```diff
--- a/voc-datalake/lambda/agents/heartbeat/handler.py
+++ b/voc-datalake/lambda/agents/heartbeat/handler.py
@@ -505,1 +505,1 @@
-    return store.record_skip(table, agent, ENGINEERING_NOT_IN_WORKSPACE, workspace=workspace)
+    return ENGINEERING_NOT_IN_WORKSPACE
```

## Red

```
_ TestTheRegistrysWalk.test_a_stray_engineering_agent_in_a_workspace_is_skipped_named_and_never_readied _
<scratch>/voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py:301: in test_a_stray_engineering_agent_in_a_workspace_is_skipped_named_and_never_readied
    assert stored['last_skip_reason'] == hb.ENGINEERING_NOT_IN_WORKSPACE
           ^^^^^^^^^^^^^^^^^^^^^^^^^^
E   KeyError: 'last_skip_reason'
FAILED <scratch>/voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py::TestTheRegistrysWalk::test_a_stray_engineering_agent_in_a_workspace_is_skipped_named_and_never_readied
============================== 1 failed in 1.80s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py::TestTheRegistrysWalk::test_a_stray_engineering_agent_in_a_workspace_is_skipped_named_and_never_readied
============================== 1 passed in 1.71s ===============================
```

```
============================== 1 passed in 1.71s ===============================
```

```
============================== 1 passed in 1.64s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.619.00 (exact grants decided per role, their aspect's priority pinned, and the heartbeat's engineering paths)'s rules, the one the break above breaks (a stray engineering agent in a workspace is skipped without its skip written to its row).
- **real_path**: it drives the product's own code (handler.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
