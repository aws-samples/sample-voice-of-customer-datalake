---
item: 7.608.00
test: voc-datalake/lambda/engineering/flow/test/test_plan_check_wiring.py::test_the_runtime_keeps_the_rounds_it_read_once_the_run_is_at_a_person_for_the_run_monitor
digest: f4949d19bb22bf9d93e7e1d04efa3432c9bfd23fd92c43aa6cd3b80ec4379601
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/3g3c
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/flow/test/test_plan_check_wiring.py::test_the_runtime_keeps_the_rounds_it_read_once_the_run_is_at_a_person_for_the_run_monitor
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 61, f2bcc5d58 (tree a3204a8a), the gate's own pinned command. The author's tree was not edited.

## Break

The runtime keeps nothing at a decision point when it has a review reader but no gate-record reader, so the plan rounds it read are never kept for the run monitor. In the scratch tree:

```diff
--- a/voc-datalake/lambda/engineering/runtime/runs.py
+++ b/voc-datalake/lambda/engineering/runtime/runs.py
@@ -839,1 +839,1 @@
-        if keep_verdicts and plan.decision_point and (self._gate_records is not None or self._reviews is not None):
+        if keep_verdicts and plan.decision_point and self._gate_records is not None:  # voc-eval2 break
```

## Red

```
_ test_the_runtime_keeps_the_rounds_it_read_once_the_run_is_at_a_person_for_the_run_monitor _
<scratch>/voc-datalake/lambda/engineering/flow/test/test_plan_check_wiring.py:92: in test_the_runtime_keeps_the_rounds_it_read_once_the_run_is_at_a_person_for_the_run_monitor
    assert _plan_rounds(client) == [('task-2', REQUEST_CHANGES), ('task-4', REQUEST_CHANGES)]
E   AssertionError: assert [] == [('task-2', '...est_changes')]
E     
E     Right contains 2 more items, first extra item: ('task-2', 'request_changes')
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/engineering/flow/test/test_plan_check_wiring.py::test_the_runtime_keeps_the_rounds_it_read_once_the_run_is_at_a_person_for_the_run_monitor
============================== 1 failed in 1.78s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/flow/test/test_plan_check_wiring.py::test_the_runtime_keeps_the_rounds_it_read_once_the_run_is_at_a_person_for_the_run_monitor
============================== 1 passed in 1.72s ===============================
```

```
============================== 1 passed in 1.71s ===============================
```

```
============================== 1 passed in 1.67s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 61 (the engineering model plan and the plan check)'s rules, the one the break above breaks (the runtime keeps nothing at a decision point when it has a review reader but no gate-record reader, so the plan rounds it read are never kept for the run monitor).
- **real_path**: it drives the product's own code (runs.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert _plan_rounds(client) == [('task-2', REQUEST_CHANGES), ('task-4', REQUEST_CHANGES)] fails (in the test function).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree a3f42673 at 4eb4d7caf18563639092f51a545aad77e6f5cd79 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
