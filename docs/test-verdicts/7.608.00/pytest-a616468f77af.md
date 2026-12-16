---
item: 7.608.00
test: voc-datalake/lambda/engineering/flow/test/test_conductor_plan_check.py::test_the_fail_reason_counts_the_requests_and_the_returns_the_checks_max_rounds_allows
digest: 4ed17e7ad7ce3bec7702ea8efc3b6c5a85ad4857d40e26a2146f096324c29eb4
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/3g3c
sha: 5115aaa68
tree: 434fb577fee33b55284e33da1327ae269c78df43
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/flow/test/test_conductor_plan_check.py::test_the_fail_reason_counts_the_requests_and_the_returns_the_checks_max_rounds_allows
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 61, f2bcc5d58 (tree a3204a8a), the gate's own pinned command. The author's tree was not edited.

## Break

The plan check's fail reason counts one request for changes fewer than its reviewer made (the old off-by-one count), so it no longer says how many times the reviewer asked. In the scratch tree:

```diff
--- a/voc-datalake/lambda/engineering/flow/conductor.py
+++ b/voc-datalake/lambda/engineering/flow/conductor.py
@@ -687,1 +687,1 @@
-            return self._state(step, DONE, verdict=NO_GO, reason=no_go_reason(sent_back, most))
+            return self._state(step, DONE, verdict=NO_GO, reason=no_go_reason(sent_back - 1, most))  # voc-eval2 break
```

## Red

```
_ test_the_fail_reason_counts_the_requests_and_the_returns_the_checks_max_rounds_allows _
<scratch>/voc-datalake/lambda/engineering/flow/test/test_conductor_plan_check.py:212: in test_the_fail_reason_counts_the_requests_and_the_returns_the_checks_max_rounds_allows
    assert (plan.steps['check'].verdict, plan.steps['check'].reason) == (NO_GO, said)
E   AssertionError: assert ('no_go', 'it... to a person') == ('no_go', 'it... to a person')
E     
E     At index 1 diff: 'its reviewer asked for changes 2 times, and the plan went back to its planner 2 times, the most its check allows (max_rounds 2): its fail arrow goes to a person' != 'its reviewer asked for changes 3 times, and the plan went back to its planner 2 times, the most its check allows (max_rounds 2): its fail arrow goes to a person'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/engineering/flow/test/test_conductor_plan_check.py::test_the_fail_reason_counts_the_requests_and_the_returns_the_checks_max_rounds_allows
============================== 1 failed in 0.31s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/flow/test/test_conductor_plan_check.py::test_the_fail_reason_counts_the_requests_and_the_returns_the_checks_max_rounds_allows
============================== 1 passed in 0.28s ===============================
```

```
============================== 1 passed in 0.28s ===============================
```

```
============================== 1 passed in 0.27s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 61 (the engineering model plan and the plan check)'s rules, the one the break above breaks (the plan check's fail reason counts one request for changes fewer than its reviewer made (the old off-by-one count), so it no longer says how many times the reviewer asked).
- **real_path**: it drives the product's own code (conductor.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert (plan.steps['check'].verdict, plan.steps['check'].reason) == (NO_GO, said)  (in the test function)
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree 434fb577 at 5115aaa68 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
