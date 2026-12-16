---
item: 7.608.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_plan_tools.py::test_a_newer_plan_listed_after_a_thousand_other_keys_is_the_one_read_never_an_older
digest: 25cc54cef6d36a815974c964acb245bbbf31ae3c371e2e1faf253391a5f8889d
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e
sha: 76ca25ebf
tree: 5ad220717216015f53c0fec8b9a1dbf905f49350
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
--- a/voc-datalake/lambda/engineering/runtime/harness/plan_tools.py
+++ b/voc-datalake/lambda/engineering/runtime/harness/plan_tools.py
@@ -101,1 +101,1 @@
-        found += run_keys(context, f'{run}{role}-', MAX_PLANNER_KEYS + 1 - len(found))
+        found += run_keys(context, f'{run}{role}-', MAX_LISTED)  # voc-eval2 break
```

## Red

```
_ test_a_newer_plan_listed_after_a_thousand_other_keys_is_the_one_read_never_an_older _
<scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_plan_tools.py:190: in test_a_newer_plan_listed_after_a_thousand_other_keys_is_the_one_read_never_an_older
    assert ('The newer plan.' in read.text, 'The older plan.' in read.text) == (True, False)
E   assert (False, True) == (True, False)
E     
E     At index 0 diff: False != True
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_plan_tools.py::test_a_newer_plan_listed_after_a_thousand_other_keys_is_the_one_read_never_an_older
============================== 1 failed in 0.66s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_plan_tools.py::test_a_newer_plan_listed_after_a_thousand_other_keys_is_the_one_read_never_an_older
============================== 1 passed in 0.64s ===============================
```

```
============================== 1 passed in 0.63s ===============================
```

```
============================== 1 passed in 0.63s ===============================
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
