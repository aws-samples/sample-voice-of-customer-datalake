---
item: 7.608.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_plan_tools.py::test_the_cap_counts_both_planners_keys_together_and_reads_a_plan_at_it_exactly
digest: e78273b4d6a556931110fdc1dda434cf412f5b7df2cd747dd27161deb84489a2
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e
sha: 4eb4d7caf18563639092f51a545aad77e6f5cd79
tree: a3f426734f65a15a44601bb0b34ac19cccb45081
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The engineering model plan's part B, the plan check (train 61; voc-lead's 17:49: option P, the plan as a record, at most two returns to the planner, then a person).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_plan_tools.py::test_the_cap_counts_both_planners_keys_together_and_reads_a_plan_at_it_exactly
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of 7.608.00's landing fixes, 76ca25ebf (tree 5ad22071), the gate's own pinned command. The author's tree was not edited.

## Break

The cap counts each role's keys alone, never the two planners' keys together. In the scratch tree:

```diff
--- a/voc-datalake/lambda/engineering/runtime/harness/coordinator.py
+++ b/voc-datalake/lambda/engineering/runtime/harness/coordinator.py
@@ -175,2 +175,3 @@
-        found += run_keys(context, prefix, cap + 1 - len(found))
-        if len(found) > cap:
+        listed = run_keys(context, prefix, cap + 1)  # voc-eval2 break
+        found += listed  # voc-eval2 break
+        if len(listed) > cap:  # voc-eval2 break
```

## Red

```
_ test_the_cap_counts_both_planners_keys_together_and_reads_a_plan_at_it_exactly _
<scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_plan_tools.py:199: in test_the_cap_counts_both_planners_keys_together_and_reads_a_plan_at_it_exactly
    assert (read.error, CANNOT_TELL in read.text, 'One key past.' in read.text) == (True, True, False)
E   assert (False, False, True) == (True, True, False)
E     
E     At index 0 diff: False != True
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_plan_tools.py::test_the_cap_counts_both_planners_keys_together_and_reads_a_plan_at_it_exactly
============================== 1 failed in 0.75s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_plan_tools.py::test_the_cap_counts_both_planners_keys_together_and_reads_a_plan_at_it_exactly
============================== 1 passed in 0.76s ===============================
```

```
============================== 1 passed in 0.75s ===============================
```

```
============================== 1 passed in 0.74s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.608.00's plan-tools landing fix's rules, the one the break above breaks (the cap counts each role's keys alone, never the two planners' keys together).
- **real_path**: it drives the product's own code (plan_tools.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: 6,000 coordinator + 4,001 hunter keys (10,001 together) pass; 'One key past.' is read: fails at assert (read.error, CANNOT_TELL in read.text, 'One key past.' in read.text) == (True, True, False).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Refitted** by voc-eval2/1 at 4eb4d7caf18563639092f51a545aad77e6f5cd79: the Break above is the earlier one's rule on the code as 7.610.00 left it (the cap counts each prefix's keys alone, now in coordinator's keys_under); the earlier diff no longer placed, or no longer broke the rule alone.
- **Judged again** by voc-eval2/1 on tree a3f42673 at 4eb4d7caf18563639092f51a545aad77e6f5cd79 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
