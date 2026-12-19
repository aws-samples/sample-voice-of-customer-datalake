---
item: 7.617.00
test: voc-datalake/lambda/api/test/test_agents_workspace.py::TestRunsInAnyWorkspace::test_run_now_starts_a_run_in_the_workspaces_own_keys
digest: 598e538a7f504f19944c936ca2a3ec92d51f91483642e4b2d1f3b71233b045cb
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_agents_workspace.py::TestRunsInAnyWorkspace::test_run_now_starts_a_run_in_the_workspaces_own_keys
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (243444ff4 with the readiness fix v2 and W1a applied, unstaged) at 243444ff4c3751aeb0bdd501a5eb4e780fb693d0 (tree bdd6e0f8), the gate's own pinned command. The author's tree was not edited.

## Break

Run now in a workspace is refused again (409, runs_not_in_workspace). In the scratch tree:

```diff
--- a/voc-datalake/lambda/api/agents_handler.py
+++ b/voc-datalake/lambda/api/agents_handler.py
@@ -775,2 +775,4 @@
-    _refuse_engineering_in_workspace(agent, context)
-    if not store.state_machine_arn():
+    _refuse_engineering_in_workspace(agent, context)
+    if context is not None:
+        raise ConflictError('no run in a workspace', code='runs_not_in_workspace')
+    if not store.state_machine_arn():
```

## Red

```
_ TestRunsInAnyWorkspace.test_run_now_starts_a_run_in_the_workspaces_own_keys __
<scratch>/voc-datalake/lambda/api/test/test_agents_workspace.py:203: in test_run_now_starts_a_run_in_the_workspaces_own_keys
    agent, run_id = _run_now(lambda_context)
                    ^^^^^^^^^^^^^^^^^^^^^^^^
<scratch>/voc-datalake/lambda/api/test/test_agents_workspace.py:75: in _run_now
    assert status == 202, answer
E   AssertionError: {'success': False, 'error': 'no run in a workspace', 'code': 'runs_not_in_workspace'}
E   assert 409 == 202
FAILED <scratch>/voc-datalake/lambda/api/test/test_agents_workspace.py::TestRunsInAnyWorkspace::test_run_now_starts_a_run_in_the_workspaces_own_keys
============================== 1 failed in 2.01s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_agents_workspace.py::TestRunsInAnyWorkspace::test_run_now_starts_a_run_in_the_workspaces_own_keys
============================== 1 passed in 1.97s ===============================
```

```
============================== 1 passed in 1.95s ===============================
```

```
============================== 1 passed in 2.05s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.617.00 (a workspace's product agents run in it)'s rules, the one the break above breaks (run now in a workspace is refused again (409, runs_not_in_workspace)).
- **real_path**: it drives the product's own code (agents_handler.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
