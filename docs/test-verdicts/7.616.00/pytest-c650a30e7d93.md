---
item: 7.616.00
test: voc-datalake/lambda/jobs/workspace_delete/test/test_sweeps.py::TestCounters::test_another_workspaces_and_the_deployments_counters_stay
digest: 0b9bd758aebfbd44e2319e9e069ae2e565fcc196c2028a0d264306c0fa1fa684
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g/author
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

A deployment administrator can run the six judgement seats on Fable 5.2, off by default and only where the account's retention allows it; native Fable's follow-ups: the run and start dialogs grey Fab…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/workspace_delete/test/test_sweeps.py::TestCounters::test_another_workspaces_and_the_deployments_counters_stay
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (e25cf6149 with 7.616.00 applied, unstaged) at e25cf614918ad899bc071cee3ad20432c762d71a (tree c3c8540f), the gate's own pinned command. The author's tree was not edited.

## Break

The delete skips its ws stage (my pre-judge's t616p33s.json#b2). In the scratch tree:

```diff
--- a/voc-datalake/lambda/jobs/workspace_delete/sweeps.py
+++ b/voc-datalake/lambda/jobs/workspace_delete/sweeps.py
@@ -776,1 +776,1 @@
-            return Batch([], {'stage': 'ws', 'start': None})
+            return Batch([], {'stage': 'rows', 'inv': None, 'todo': [], 'inv_done': False, 'start': None})
```

## Red

```
____ TestCounters.test_another_workspaces_and_the_deployments_counters_stay ____
<scratch>/voc-datalake/lambda/jobs/workspace_delete/test/test_sweeps.py:286: in test_another_workspaces_and_the_deployments_counters_stay
    assert (_partition(seeded.aggregates, mine), len(_partition(seeded.aggregates, others)),
E   AssertionError: assert ([{'pk': 'WS#..., ...}], 1, 1) == ([], 1, 1)
E     
E     At index 0 diff: [{'pk': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#METRIC#daily_subcategory#delivery#only_mine', 'sk': '2026-12-18', 'count': Decimal('1'), 'updated_at': '2026-12-19T12:00:01.393229+00:00', 'ws_counter': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#COUNTERS'}] != []
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/jobs/workspace_delete/test/test_sweeps.py::TestCounters::test_another_workspaces_and_the_deployments_counters_stay
============================== 1 failed in 2.41s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/workspace_delete/test/test_sweeps.py::TestCounters::test_another_workspaces_and_the_deployments_counters_stay
============================== 1 passed in 2.35s ===============================
```

```
============================== 1 passed in 2.36s ===============================
```

```
============================== 1 passed in 2.38s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.616.00 (Fable for the judgement seats; a workspace's every counter swept at its delete)'s rules, the one the break above breaks (the delete skips its ws stage (my pre-judge's t616p33s.json#b2)).
- **real_path**: it drives the product's own code (sweeps.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree bdd6e0f8 at 243444ff4c3751aeb0bdd501a5eb4e780fb693d0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
