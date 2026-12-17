---
item: 7.608.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_plan_tools.py::test_a_newer_plan_listed_after_a_thousand_other_keys_is_the_one_read_never_an_older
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_plan_tools.py::test_a_newer_plan_listed_after_a_thousand_other_keys_is_the_one_read_never_an_older
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of 7.608.00's landing fixes, 76ca25ebf (tree 5ad22071), the gate's own pinned command. The author's tree was not edited.

## Break

Each planner role's listing stops at 1,000 keys (the first page), so a plan listed later is never seen. In the scratch tree:

```diff
--- a/voc-datalake/lambda/engineering/runtime/harness/coordinator.py
+++ b/voc-datalake/lambda/engineering/runtime/harness/coordinator.py
@@ -175,1 +175,1 @@
-        found += run_keys(context, prefix, cap + 1 - len(found))
+        found += run_keys(context, prefix, min(1_000, cap + 1 - len(found)))  # voc-eval2 break
```

## Red

```
_ test_a_newer_plan_listed_after_a_thousand_other_keys_is_the_one_read_never_an_older _
<scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_plan_tools.py:162: in test_a_newer_plan_listed_after_a_thousand_other_keys_is_the_one_read_never_an_older
    assert ('The newer plan.' in read.text, 'The older plan.' in read.text) == (True, False)
E   assert (False, True) == (True, False)
E     
E     At index 0 diff: False != True
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_plan_tools.py::test_a_newer_plan_listed_after_a_thousand_other_keys_is_the_one_read_never_an_older
============================== 1 failed in 0.70s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_plan_tools.py::test_a_newer_plan_listed_after_a_thousand_other_keys_is_the_one_read_never_an_older
============================== 1 passed in 0.69s ===============================
```

```
============================== 1 passed in 0.68s ===============================
```

```
============================== 1 passed in 0.68s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.608.00's plan-tools landing fix's rules, the one the break above breaks (each planner role's listing stops at 1,000 keys (the first page), so a plan listed later is never seen).
- **real_path**: it drives the product's own code (plan_tools.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: hunter-2's newer plan (key 1,002 in the hunter- listing) is cut off; the older plan is read: fails at assert ('The newer plan.' in read.text, 'The older plan.' in read.text) == (True, False).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Refitted** by voc-eval2/1 at 4eb4d7caf18563639092f51a545aad77e6f5cd79: the Break above is the earlier one's rule on the code as 7.610.00 left it (each prefix's listing stops at its first page, now in coordinator's keys_under); the earlier diff no longer placed, or no longer broke the rule alone.
- **Judged again** by voc-eval2/1 on tree a3f42673 at 4eb4d7caf18563639092f51a545aad77e6f5cd79 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
