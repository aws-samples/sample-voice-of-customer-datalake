---
item: 7.617.00
test: voc-datalake/lambda/shared/test/test_agents_on.py::test_a_row_rests_only_while_it_holds_the_since_the_tick_read_and_an_enable_wakes_it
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_agents_on.py::test_a_row_rests_only_while_it_holds_the_since_the_tick_read_and_an_enable_wakes_it
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (243444ff4 with the readiness fix v2 and W1a applied, unstaged) at 243444ff4c3751aeb0bdd501a5eb4e780fb693d0 (tree bdd6e0f8), the gate's own pinned command. The author's tree was not edited.

## Break

The rest is unconditional (an enable since the tick's read is rested anyway). In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/agents_on.py
+++ b/voc-datalake/lambda/shared/agents_on.py
@@ -83,1 +83,1 @@
-                          ConditionExpression='since = :since',
+                          ConditionExpression='since = :since OR attribute_exists(pk)',
```

## Red

```
_ test_a_row_rests_only_while_it_holds_the_since_the_tick_read_and_an_enable_wakes_it _
<scratch>/voc-datalake/lambda/shared/test/test_agents_on.py:56: in test_a_row_rests_only_while_it_holds_the_since_the_tick_read_and_an_enable_wakes_it
    assert agents_on.rest_if_unchanged(table, A, 'first', 'now') is False
E   AssertionError: assert True is False
E    +  where True = <function rest_if_unchanged at 0xf478bf471c70>(dynamodb.Table(name='agents'), 'ws_01JD8X6V3KQ0Z5R7T9W2M4N6PA', 'first', 'now')
E    +    where <function rest_if_unchanged at 0xf478bf471c70> = agents_on.rest_if_unchanged
FAILED <scratch>/voc-datalake/lambda/shared/test/test_agents_on.py::test_a_row_rests_only_while_it_holds_the_since_the_tick_read_and_an_enable_wakes_it
============================== 1 failed in 1.56s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_agents_on.py::test_a_row_rests_only_while_it_holds_the_since_the_tick_read_and_an_enable_wakes_it
============================== 1 passed in 1.55s ===============================
```

```
============================== 1 passed in 1.57s ===============================
```

```
============================== 1 passed in 1.58s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.617.00 (a workspace's product agents run in it)'s rules, the one the break above breaks (the rest is unconditional (an enable since the tick's read is rested anyway)).
- **real_path**: it drives the product's own code (agents_on.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree bdd6e0f8 at 243444ff4c3751aeb0bdd501a5eb4e780fb693d0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
