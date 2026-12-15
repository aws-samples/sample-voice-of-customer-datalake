---
item: 7.597.00
test: voc-datalake/lambda/shared/test/test_intake_age_alarm.py::test_one_alarm_on_the_intake_queues_oldest_message_over_the_threshold
digest: 96999968d412622fa78cbdc7bde45019cce0172d87f301fc10057597049b6a35
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: 2245904fa
tree: d96f0bc4e8a5d8a878c17bad9e3ba807f3cfbd9a
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The owner's follow-up 3 (12-14, "Yes, all four"): an alert on mail waiting too long in the email intake queue, so a consumer that no longer receives (M3's manual hold not resumed, a deleted mapping) i…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_intake_age_alarm.py::test_one_alarm_on_the_intake_queues_oldest_message_over_the_threshold
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 63 commit 2245904fa (tree d96f0bc4), the gate's own pinned command. The author's tree was not edited.

## Break

The alarm watches the queue's visible message count instead of its oldest message's age. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/ops_alerts.py
+++ b/voc-datalake/lambda/shared/ops_alerts.py
@@ -388,1 +388,3 @@
-        **_single_metric('AWS/SQS', 'ApproximateAgeOfOldestMessage', ('QueueName', targets.intake_queue), 'Maximum'),
+        **_single_metric('AWS/SQS',
+                         'ApproximateNumberOfMessagesVisible',  # voc-eval2 break
+                         ('QueueName', targets.intake_queue), 'Maximum'),
```

## Red

```
____ test_one_alarm_on_the_intake_queues_oldest_message_over_the_threshold _____
<scratch>/voc-datalake/lambda/shared/test/test_intake_age_alarm.py:27: in test_one_alarm_on_the_intake_queues_oldest_message_over_the_threshold
    assert (alarm['Namespace'], alarm['MetricName'], alarm['Dimensions']) == (
E   AssertionError: assert ('AWS/SQS', '...-us-east-1'}]) == ('AWS/SQS', '...-us-east-1'}])
E     
E     At index 1 diff: 'ApproximateNumberOfMessagesVisible' != 'ApproximateAgeOfOldestMessage'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_intake_age_alarm.py::test_one_alarm_on_the_intake_queues_oldest_message_over_the_threshold
============================== 1 failed in 0.55s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_intake_age_alarm.py::test_one_alarm_on_the_intake_queues_oldest_message_over_the_threshold
============================== 1 passed in 0.97s ===============================
```

```
============================== 1 passed in 0.52s ===============================
```

```
============================== 1 passed in 0.51s ===============================
```

## Reasons

- **tests_item**: the test pins one of the intake age alarm's rules, the one the break above breaks (the alarm watches the queue's visible message count instead of its oldest message's age.).
- **real_path**: it drives the product's own code (ops_alerts.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert (alarm['Namespace'], alarm['MetricName'], alarm['Dimensions']) == ('AWS/SQS', 'ApproximateAgeOfOldestMessage', [...])
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
