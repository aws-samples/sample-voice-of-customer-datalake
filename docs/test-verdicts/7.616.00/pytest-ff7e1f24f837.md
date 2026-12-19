---
item: 7.616.00
test: voc-datalake/lambda/shared/test/test_backfill_ws_counter_script.py::test_a_row_set_between_the_scan_and_the_write_is_skipped_not_overwritten
digest: 71bf4cb8ea003962521a829b9858e702ac12812231cb040410f0c98619d9a792
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g/author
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_backfill_ws_counter_script.py::test_a_row_set_between_the_scan_and_the_write_is_skipped_not_overwritten
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (e25cf6149 with 7.616.00 applied, unstaged) at e25cf614918ad899bc071cee3ad20432c762d71a (tree c3c8540f), the gate's own pinned command. The author's tree was not edited.

## Break

The write no longer waits for no ws_counter (my pre-judge's t616bfs.json#k1). In the scratch tree:

```diff
--- a/voc-datalake/scripts/retention/backfill_ws_counter.py
+++ b/voc-datalake/scripts/retention/backfill_ws_counter.py
@@ -77,1 +77,1 @@
-                ConditionExpression='attribute_exists(pk) AND attribute_not_exists(#c)',
+                ConditionExpression='attribute_exists(pk)',
```

## Red

```
___ test_a_row_set_between_the_scan_and_the_write_is_skipped_not_overwritten ___
<scratch>/voc-datalake/lambda/shared/test/test_backfill_ws_counter_script.py:88: in test_a_row_set_between_the_scan_and_the_write_is_skipped_not_overwritten
    assert ((report.updated, report.skipped), row['ws_counter']) == ((0, 3), 'set-meanwhile')
E   AssertionError: assert ((3, 0), 'WS#...7D8#COUNTERS') == ((0, 3), 'set-meanwhile')
E     
E     At index 0 diff: (3, 0) != (0, 3)
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_backfill_ws_counter_script.py::test_a_row_set_between_the_scan_and_the_write_is_skipped_not_overwritten
============================== 1 failed in 1.46s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_backfill_ws_counter_script.py::test_a_row_set_between_the_scan_and_the_write_is_skipped_not_overwritten
============================== 1 passed in 1.44s ===============================
```

```
============================== 1 passed in 1.47s ===============================
```

```
============================== 1 passed in 1.46s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.616.00 (Fable for the judgement seats; a workspace's every counter swept at its delete)'s rules, the one the break above breaks (the write no longer waits for no ws_counter (my pre-judge's t616bfs.json#k1)).
- **real_path**: it drives the product's own code (backfill_ws_counter.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
