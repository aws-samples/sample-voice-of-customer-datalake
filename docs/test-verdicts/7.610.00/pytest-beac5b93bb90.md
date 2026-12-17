---
item: 7.610.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_plan_tools.py::test_a_planners_keys_beside_its_plans_never_count_toward_the_cap
digest: e78273b4d6a556931110fdc1dda434cf412f5b7df2cd747dd27161deb84489a2
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/author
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

M3 on b- and the owner's follow-ups: M3's applied run no longer refuses under its own freeze, and a failed retention run names its error; M1 refuses while voc-projects' TTL is off, without ever closi…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_plan_tools.py::test_a_planners_keys_beside_its_plans_never_count_toward_the_cap
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's 4eb4d7caf18563639092f51a545aad77e6f5cd79 (tree a3f42673), the gate's own pinned command. The author's tree was not edited.

## Break

each planner's whole folder listed: its logs counted In the scratch tree:

```diff
--- a/voc-datalake/lambda/engineering/runtime/harness/plan_tools.py
+++ b/voc-datalake/lambda/engineering/runtime/harness/plan_tools.py
@@ -116,1 +116,1 @@
-    found = keys_under(context, [f'{folder}commits/{context.commit}/_plan/' for folder in folders], MAX_PLANNER_KEYS)
+    found = keys_under(context, [folder for folder in folders], MAX_PLANNER_KEYS)
```

## Red

```
_______ test_a_planners_keys_beside_its_plans_never_count_toward_the_cap _______
<scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_plan_tools.py:212: in test_a_planners_keys_beside_its_plans_never_count_toward_the_cap
    assert (read.error, 'The plan.' in read.text) == (False, True)
E   assert (True, False) == (False, True)
E     
E     At index 0 diff: True != False
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_plan_tools.py::test_a_planners_keys_beside_its_plans_never_count_toward_the_cap
============================== 1 failed in 0.76s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_plan_tools.py::test_a_planners_keys_beside_its_plans_never_count_toward_the_cap
============================== 1 passed in 0.67s ===============================
```

```
============================== 1 passed in 0.68s ===============================
```

```
============================== 1 passed in 0.68s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.610.00's's rules, the one the break above breaks (each planner's whole folder listed: its logs counted).
- **real_path**: it drives the product's own code (plan_tools.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion:  (assert (True, False) == (False, True))
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
