---
item: 7.608.00
test: voc-datalake/lambda/engineering/flow/test/test_conductor_plan_check.py::test_a_round_not_read_yet_anywhere_in_the_check_keeps_it_running_never_counted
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/flow/test/test_conductor_plan_check.py::test_a_round_not_read_yet_anywhere_in_the_check_keeps_it_running_never_counted
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 61, f2bcc5d58 (tree a3204a8a), the gate's own pinned command. The author's tree was not edited.

## Break

Only an unread last round keeps the check running; an unread earlier round is passed over and the rest counted on a guess. In the scratch tree:

```diff
--- a/voc-datalake/lambda/engineering/flow/conductor.py
+++ b/voc-datalake/lambda/engineering/flow/conductor.py
@@ -679,1 +679,1 @@
-        if len(read) < len(reviews) or UNREAD in rounds:   # (any round not read yet: never counted on a guess)
+        if len(read) < len(reviews) or rounds[-1:] == (UNREAD,):  # voc-eval2 break
```

## Red

```
_ test_a_round_not_read_yet_anywhere_in_the_check_keeps_it_running_never_counted _
<scratch>/voc-datalake/lambda/engineering/flow/test/test_conductor_plan_check.py:164: in test_a_round_not_read_yet_anywhere_in_the_check_keeps_it_running_never_counted
    assert states['check'].status == RUNNING
E   AssertionError: assert 'ready' == 'running'
E     
E     - running
E     + ready
FAILED <scratch>/voc-datalake/lambda/engineering/flow/test/test_conductor_plan_check.py::test_a_round_not_read_yet_anywhere_in_the_check_keeps_it_running_never_counted
============================== 1 failed in 0.31s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/flow/test/test_conductor_plan_check.py::test_a_round_not_read_yet_anywhere_in_the_check_keeps_it_running_never_counted
============================== 1 passed in 0.29s ===============================
```

```
============================== 1 passed in 0.28s ===============================
```

```
============================== 1 passed in 0.28s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 61 (the engineering model plan and the plan check)'s rules, the one the break above breaks (only an unread last round keeps the check running; an unread earlier round is passed over and the rest counted on a guess).
- **real_path**: it drives the product's own code (conductor.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert states['check'].status == RUNNING fails (in the test function).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree 434fb577 at 5115aaa68 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
