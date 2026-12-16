---
item: 7.608.00
test: voc-datalake/lambda/engineering/orchestration/test/test_orchestration_validate.py::test_each_check_catches_what_it_is_for[a-plan-check-with-max-parallel]
digest: 8fbfebe49e83bc901965fbae247f0ddc31b9ff8a271f90e2f29cddcb9cfa8364
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/3g3c
sha: f2bcc5d58
tree: a3204a8a3c9d94e093da64173607d95932edfc45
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/engineering/orchestration/test/test_orchestration_validate.py::test_each_check_catches_what_it_is_for[a-plan-check-with-max-parallel]'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 61, f2bcc5d58 (tree a3204a8a), the gate's own pinned command. The author's tree was not edited.

## Break

The template validator drops any flow-schema error that names max_parallel, so a plan check with max_parallel is no longer reported. In the scratch tree:

```diff
--- a/voc-datalake/lambda/engineering/orchestration/validate.py
+++ b/voc-datalake/lambda/engineering/orchestration/validate.py
@@ -129,1 +129,1 @@
-              for error in errors('flow', flow, sources.root)]
+              for error in errors('flow', flow, sources.root) if 'max_parallel' not in error]  # voc-eval2 break
```

## Red

```
____ test_each_check_catches_what_it_is_for[a-plan-check-with-max-parallel] ____
<scratch>/voc-datalake/lambda/engineering/orchestration/test/test_orchestration_validate.py:121: in test_each_check_catches_what_it_is_for
    assert any(re.search(problem, line) for line in found), found
E   AssertionError: ["flows/feature.yaml compiled: a plan check's settings are assert, max_rounds, planner, reviewer (check)", "flows/feat...compiled: a step's params.max_parallel is a whole number from 1 to 50, on an agent, a board or a quality gate (check)"]
E   assert False
E    +  where False = any(<generator object test_each_check_catches_what_it_is_for.<locals>.<genexpr> at 0xe568c4813100>)
FAILED <scratch>/voc-datalake/lambda/engineering/orchestration/test/test_orchestration_validate.py::test_each_check_catches_what_it_is_for[a-plan-check-with-max-parallel]
============================== 1 failed in 0.57s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/orchestration/test/test_orchestration_validate.py::test_each_check_catches_what_it_is_for[a-plan-check-with-max-parallel]
============================== 1 passed in 0.51s ===============================
```

```
============================== 1 passed in 0.50s ===============================
```

```
============================== 1 passed in 0.53s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 61 (the engineering model plan and the plan check)'s rules, the one the break above breaks (the template validator drops any flow-schema error that names max_parallel, so a plan check with max_parallel is no longer reported).
- **real_path**: it drives the product's own code (validate.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert any(re.search(problem, line) for line in found), found  (in the test function)
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
