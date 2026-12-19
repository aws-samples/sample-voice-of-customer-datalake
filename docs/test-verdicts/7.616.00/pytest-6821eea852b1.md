---
item: 7.616.00
test: voc-datalake/lambda/shared/test/test_rebuild_aggregates_script.py::test_a_workspace_rebuild_keeps_every_row_on_the_workspaces_counters_index
digest: 819f51488d55d5dda663cb12ae66ac417a230cc3aa9308d482cd65bbc97678a3
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g
sha: e25cf614918ad899bc071cee3ad20432c762d71a
tree: c3c8540fc1306be5483958bff5eed7c0f6b85998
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_rebuild_aggregates_script.py::test_a_workspace_rebuild_keeps_every_row_on_the_workspaces_counters_index
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (e25cf6149 with 7.616.00 applied, unstaged) at e25cf614918ad899bc071cee3ad20432c762d71a (tree c3c8540f), the gate's own pinned command. The author's tree was not edited.

## Break

A zeroed row is put without its workspace's counters partition (the rebuilt ones keep it). In the scratch tree:

```diff
--- a/voc-datalake/scripts/retention/rebuild_aggregates.py
+++ b/voc-datalake/scripts/retention/rebuild_aggregates.py
@@ -282,1 +282,3 @@
-        desired = desired_item(pk, day, values, started_iso, plan.scope)
+        desired = desired_item(pk, day, values, started_iso, plan.scope)
+        if values.get('count') == 0:
+            desired.pop('ws_counter', None)
```

## Red

```
__ test_a_workspace_rebuild_keeps_every_row_on_the_workspaces_counters_index ___
<scratch>/voc-datalake/lambda/shared/test/test_rebuild_aggregates_script.py:200: in test_a_workspace_rebuild_keeps_every_row_on_the_workspaces_counters_index
    assert set(index.values()) == {f'WS#{WS}#COUNTERS'}
E   AssertionError: assert {None, 'WS#ws...7D8#COUNTERS'} == {'WS#ws_01JC3...7D8#COUNTERS'}
E     
E     Extra items in the left set:
E     None
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_rebuild_aggregates_script.py::test_a_workspace_rebuild_keeps_every_row_on_the_workspaces_counters_index
============================== 1 failed in 1.69s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_rebuild_aggregates_script.py::test_a_workspace_rebuild_keeps_every_row_on_the_workspaces_counters_index
============================== 1 passed in 1.64s ===============================
```

```
============================== 1 passed in 1.80s ===============================
```

```
============================== 1 passed in 1.83s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.616.00 (Fable for the judgement seats; a workspace's every counter swept at its delete)'s rules, the one the break above breaks (a zeroed row is put without its workspace's counters partition (the rebuilt ones keep it)).
- **real_path**: it drives the product's own code (rebuild_aggregates.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
