---
item: 7.617.00
test: voc-datalake/lambda/agents/test/test_state_machine_run_scope.py::test_the_conductor_refuses_a_malformed_scope_before_any_read[init]
digest: 7a5a32f696f7f68b6a66792cf0fb9cc6e398f2c6cb8d48b0a18e7765c6a96e29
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



## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/agents/test/test_state_machine_run_scope.py::test_the_conductor_refuses_a_malformed_scope_before_any_read[init]'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (243444ff4 with the readiness fix v2 and W1a applied, unstaged) at 243444ff4c3751aeb0bdd501a5eb4e780fb693d0 (tree bdd6e0f8), the gate's own pinned command. The author's tree was not edited.

## Break

The conductor takes a malformed scope as the deployment's instead of refusing it. In the scratch tree:

```diff
--- a/voc-datalake/lambda/agents/conductor/handler.py
+++ b/voc-datalake/lambda/agents/conductor/handler.py
@@ -487,1 +487,4 @@
-        store.bind_scope(run_scope(event_scope(event)))
+        try:
+            store.bind_scope(run_scope(event_scope(event)))
+        except ValueError:
+            store.bind_scope(None)
```

## Red

```
______ test_the_conductor_refuses_a_malformed_scope_before_any_read[init] ______
<scratch>/voc-datalake/lambda/agents/test/test_state_machine_run_scope.py:104: in test_the_conductor_refuses_a_malformed_scope_before_any_read
    pytest.raises(ValueError, match='workspace'):
    ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   Failed: DID NOT RAISE ValueError
FAILED <scratch>/voc-datalake/lambda/agents/test/test_state_machine_run_scope.py::test_the_conductor_refuses_a_malformed_scope_before_any_read[init]
============================== 1 failed in 0.71s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/agents/test/test_state_machine_run_scope.py::test_the_conductor_refuses_a_malformed_scope_before_any_read[init]
============================== 1 passed in 0.68s ===============================
```

```
============================== 1 passed in 0.68s ===============================
```

```
============================== 1 passed in 0.67s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.617.00 (a workspace's product agents run in it)'s rules, the one the break above breaks (the conductor takes a malformed scope as the deployment's instead of refusing it).
- **real_path**: it drives the product's own code (handler.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree 08b1f94e at eaeea185b425572277176c6412ff06af17de49af (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
