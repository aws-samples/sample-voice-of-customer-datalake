---
item: 7.617.00
test: voc-datalake/lambda/shared/test/test_agents_on.py::test_a_row_naming_no_workspace_or_another_than_its_key_is_left_out
digest: c89ed3ab9b631e3976a0fbfeca13cdf97c826b713adb0723cc4f580ab8e49f49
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_agents_on.py::test_a_row_naming_no_workspace_or_another_than_its_key_is_left_out
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (243444ff4 with the readiness fix v2 and W1a applied, unstaged) at 243444ff4c3751aeb0bdd501a5eb4e780fb693d0 (tree bdd6e0f8), the gate's own pinned command. The author's tree was not edited.

## Break

The registry lists a row naming no workspace id, or another than its key. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/agents_on.py
+++ b/voc-datalake/lambda/shared/agents_on.py
@@ -54,1 +54,1 @@
-        if is_workspace_id(ws) and item.get('sk') == f'{WORKSPACE_PREFIX}{ws}' and 'idle_since' not in item:
+        if ws and 'idle_since' not in item:
```

## Red

```
______ test_a_row_naming_no_workspace_or_another_than_its_key_is_left_out ______
<scratch>/voc-datalake/lambda/shared/test/test_agents_on.py:34: in test_a_row_naming_no_workspace_or_another_than_its_key_is_left_out
    assert agents_on.listed(table) == ([], None)
E   AssertionError: assert ([('not-a-wor..., 's')], None) == ([], None)
E     
E     At index 0 diff: [('not-a-workspace', 's'), ('ws_01JD8X6V3KQ0Z5R7T9W2M4N6PC', 's')] != []
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_agents_on.py::test_a_row_naming_no_workspace_or_another_than_its_key_is_left_out
============================== 1 failed in 1.60s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_agents_on.py::test_a_row_naming_no_workspace_or_another_than_its_key_is_left_out
============================== 1 passed in 1.55s ===============================
```

```
============================== 1 passed in 1.57s ===============================
```

```
============================== 1 passed in 1.57s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.617.00 (a workspace's product agents run in it)'s rules, the one the break above breaks (the registry lists a row naming no workspace id, or another than its key).
- **real_path**: it drives the product's own code (agents_on.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree bdd6e0f8 at 243444ff4c3751aeb0bdd501a5eb4e780fb693d0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
