---
item: 7.616.00
test: voc-datalake/lambda/api/test/test_route_admin_gates.py::test_the_engineering_name_gate_is_the_engineering_gate_after_the_agents_seam
digest: f42aaed020bd7dae07bf3d414111bd43dced13d49912840c55b9b04bc3966ac7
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

A deployment administrator can run the six judgement seats on Fable 5.2, off by default and only where the account's retention allows it; native Fable's follow-ups: the run and start dialogs grey Fab…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_route_admin_gates.py::test_the_engineering_name_gate_is_the_engineering_gate_after_the_agents_seam
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (e25cf6149 with 7.616.00 applied, unstaged) at e25cf614918ad899bc071cee3ad20432c762d71a (tree c3c8540f), the gate's own pinned command. The author's tree was not edited.

## Break

The name gate skips the agents' seam (404 while the engineering agents are off). In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/engineering_gate.py
+++ b/voc-datalake/lambda/shared/engineering_gate.py
@@ -64,3 +64,2 @@
-    require_engineering_on()
-    caller = require_engineering_admin(event)
-    return caller.username or caller.subject
+    caller = require_engineering_admin(event)
+    return caller.username or caller.subject
```

## Red

```
_ test_the_engineering_name_gate_is_the_engineering_gate_after_the_agents_seam _
<scratch>/voc-datalake/lambda/api/test/test_route_admin_gates.py:1505: in test_the_engineering_name_gate_is_the_engineering_gate_after_the_agents_seam
    assert [type(stmt) for stmt in body] == [ast.Expr, ast.Assign, ast.Return]
E   AssertionError: assert [<class 'ast....'ast.Return'>] == [<class 'ast....'ast.Return'>]
E     
E     At index 0 diff: <class 'ast.Assign'> != <class 'ast.Expr'>
E     Right contains one more item: <class 'ast.Return'>
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_route_admin_gates.py::test_the_engineering_name_gate_is_the_engineering_gate_after_the_agents_seam
============================== 1 failed in 1.70s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_route_admin_gates.py::test_the_engineering_name_gate_is_the_engineering_gate_after_the_agents_seam
============================== 1 passed in 1.71s ===============================
```

```
============================== 1 passed in 1.60s ===============================
```

```
============================== 1 passed in 1.61s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.616.00 (Fable for the judgement seats; a workspace's every counter swept at its delete)'s rules, the one the break above breaks (the name gate skips the agents' seam (404 while the engineering agents are off)).
- **real_path**: it drives the product's own code (engineering_gate.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion or expectation fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree 15c13dce at 0e0dec2a1a08758359667afb74b4ccca69b7b499 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
