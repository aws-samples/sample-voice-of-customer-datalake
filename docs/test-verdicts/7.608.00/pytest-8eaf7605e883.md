---
item: 7.608.00
test: voc-datalake/lambda/engineering/flow/test/test_record_plan_rounds.py::test_a_round_with_no_review_of_its_own_or_one_that_does_not_read_is_no_record_and_none_read_is_unread
digest: 374ee0989c876e7732ccaed3c0319b105962e28faf090572c1a54ef78a3a4d06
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/flow/test/test_record_plan_rounds.py::test_a_round_with_no_review_of_its_own_or_one_that_does_not_read_is_no_record_and_none_read_is_unread
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 61, f2bcc5d58 (tree a3204a8a), the gate's own pinned command. The author's tree was not edited.

## Break

A round whose own review is missing or off its shape reads as unread (the check keeps running) instead of no_record (a person decides). In the scratch tree:

```diff
--- a/voc-datalake/lambda/engineering/flow/record.py
+++ b/voc-datalake/lambda/engineering/flow/record.py
@@ -206,1 +206,1 @@
-    return verdict_said if verdict_said in (APPROVE, REQUEST_CHANGES) else NO_RECORD
+    return verdict_said if verdict_said in (APPROVE, REQUEST_CHANGES) else UNREAD  # voc-eval2 break
```

## Red

```
_ test_a_round_with_no_review_of_its_own_or_one_that_does_not_read_is_no_record_and_none_read_is_unread _
<scratch>/voc-datalake/lambda/engineering/flow/test/test_record_plan_rounds.py:50: in test_a_round_with_no_review_of_its_own_or_one_that_does_not_read_is_no_record_and_none_read_is_unread
    assert plan_rounds(FLOW, tasks, 'default', RUN, _reader(records)) == {'check': (NO_RECORD, NO_RECORD, NO_RECORD)}
E   AssertionError: assert {'check': ('n...d', 'unread')} == {'check': ('n... 'no_record')}
E     
E     Differing items:
E     {'check': ('no_record', 'no_record', 'unread')} != {'check': ('no_record', 'no_record', 'no_record')}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/engineering/flow/test/test_record_plan_rounds.py::test_a_round_with_no_review_of_its_own_or_one_that_does_not_read_is_no_record_and_none_read_is_unread
============================== 1 failed in 1.42s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/flow/test/test_record_plan_rounds.py::test_a_round_with_no_review_of_its_own_or_one_that_does_not_read_is_no_record_and_none_read_is_unread
============================== 1 passed in 1.36s ===============================
```

```
============================== 1 passed in 1.34s ===============================
```

```
============================== 1 passed in 1.38s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 61 (the engineering model plan and the plan check)'s rules, the one the break above breaks (a round whose own review is missing or off its shape reads as unread (the check keeps running) instead of no_record (a person decides)).
- **real_path**: it drives the product's own code (record.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert plan_rounds(FLOW, tasks, 'default', RUN, _reader(records)) == {'check': (NO_RECORD, NO_RECORD, NO_RECORD)} fails (in the test function).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree a3f42673 at 4eb4d7caf18563639092f51a545aad77e6f5cd79 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
