---
item: 7.528.00
test: voc-datalake/lambda/jobs/workspace_delete/test/test_engineering_discard_sweep.py::TestTheDiscardOfDefault::test_a_routes_delete_of_that_workspace_reaches_none_of_it
digest: 5ce0b0066b54ae751e614e0b4906bee8e17dc0b759e9893afd9f19167dfb5d3c
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-j/author
sha: ecf475a6b
tree: 7b539b1bc82e967b38624ea3acf004e3bd66d62a
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M4: a discard with the engineering agents on, the owner's decision 4 of 2026-12-09: its own engineering sweep, its IAM scoped to default's engineering data only (tenet 6).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/workspace_delete/test/test_engineering_discard_sweep.py::TestTheDiscardOfDefault::test_a_routes_delete_of_that_workspace_reaches_none_of_it
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 38's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at ecf475a6b.

## Break

A route's delete of the same workspace takes the engineering data too.

```diff
diff --git a/voc-datalake/lambda/jobs/workspace_delete/sweeps.py b/voc-datalake/lambda/jobs/workspace_delete/sweeps.py
--- a/voc-datalake/lambda/jobs/workspace_delete/sweeps.py
+++ b/voc-datalake/lambda/jobs/workspace_delete/sweeps.py
@@ -1048,7 +1048,7 @@
     """Whether the job is M4's discard of the one id ``-c discardWorkspace`` names (the variable is read once at import;
     the module attribute is read at each call, so a test patches it): the copies M2 made of the deployment's engineering data, under default's id, which only that discard's
     grants reach. A route's delete of that workspace, or a discard of any other, is not."""
-    return bool(DISCARD_ENGINEERING_WORKSPACE) and ctx.scope.ws == DISCARD_ENGINEERING_WORKSPACE and is_discard(ctx.job)
+    return bool(DISCARD_ENGINEERING_WORKSPACE) and ctx.scope.ws == DISCARD_ENGINEERING_WORKSPACE  # voc-eval3 break
 
 
 def engineering_workspace(ctx: Context) -> bool:
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/workspace_delete/test/test_engineering_discard_sweep.py F [100%]
voc-datalake/lambda/jobs/workspace_delete/test/test_engineering_discard_sweep.py:97: in test_a_routes_delete_of_that_workspace_reaches_none_of_it
E   AssertionError: assert ([], [], []) == ([{'pk': 'WS#...ested'}, ...])
E     
E     At index 0 diff: [] != [{'pk': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#AMEM#PERSON#sub-ada', 'sk': 'MEM#m1', 'body': 'kept by ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'}, {'pk': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#REPO#conn-1', 'sk': 'KPACK#style', 'body': 'kept by ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'}, {'pk': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#RUN#01JD0000000000000000000001', 'sk': 'META', 'body': 'kept by ws_01JC3Q8
E     
E     ...Full output truncated, use '-vv' to show
FAILED voc-datalake/lambda/jobs/workspace_delete/test/test_engineering_discard_sweep.py::TestTheDiscardOfDefault::test_a_routes_delete_of_that_workspace_reaches_none_of_it
========================= 1 failed, 1 warning in 2.63s =========================
```

## Green

After `sweeps.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/workspace_delete/test/test_engineering_discard_sweep.py . [100%]
========================= 1 passed, 1 warning in 2.55s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/workspace_delete/test/test_engineering_discard_sweep.py . [100%]
========================= 1 passed, 1 warning in 2.54s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/workspace_delete/test/test_engineering_discard_sweep.py . [100%]
========================= 1 passed, 1 warning in 2.61s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A routes delete of that workspace reaches none of it.
- **Real path.** The real M4 code the test names (the workspace delete job and its sweeps, the discard script, the reviewed run and the ops alarms), driven as its callers drive it, the AWS calls against moto where it makes any; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (a route's delete of the same workspace takes the engineering data too), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 38 as 7.528.00 (at ecf475a6b, tree 7b539b1b), the first record of this test. The Break, Red and Green above are this run's.
