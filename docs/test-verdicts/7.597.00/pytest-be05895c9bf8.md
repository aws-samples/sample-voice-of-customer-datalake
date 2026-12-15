---
item: 7.597.00
test: voc-datalake/lambda/shared/test/test_intake_age_alarm.py::test_no_alarm_without_the_inbox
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_intake_age_alarm.py::test_no_alarm_without_the_inbox
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 63 commit 2245904fa (tree d96f0bc4), the gate's own pinned command. The author's tree was not edited.

## Break

The intake age alarm is made exactly when no intake queue is configured, so a deployment without the inbox gets it. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/ops_alerts.py
+++ b/voc-datalake/lambda/shared/ops_alerts.py
@@ -424,2 +424,2 @@
-    if targets.intake_queue:
-        alarms.append(_intake_age_alarm(targets))
+    if not targets.intake_queue:  # voc-eval2 break
+        alarms.append(_intake_age_alarm(targets))
```

## Red

```
_______________________ test_no_alarm_without_the_inbox ________________________
<scratch>/voc-datalake/lambda/shared/test/test_intake_age_alarm.py:22: in test_no_alarm_without_the_inbox
    assert SLUG not in _alarms(TARGETS)
E   assert 'email-intake-age' not in {'email-intake-age': {'AlarmName': 'voc-alerts-123456789012-us-east-1-email-intake-age', 'AlarmDescription': "Mail has...armActions': ['arn:aws:sns:us-east-1:123456789012:voc-ops-alarms'], 'ComparisonOperator': 'GreaterThanThreshold', ...}}
E    +  where {'email-intake-age': {'AlarmName': 'voc-alerts-123456789012-us-east-1-email-intake-age', 'AlarmDescription': "Mail has...armActions': ['arn:aws:sns:us-east-1:123456789012:voc-ops-alarms'], 'ComparisonOperator': 'GreaterThanThreshold', ...}} = _alarms({'OPS_ALERTS_TOPIC_ARN': 'arn:aws:sns:us-east-1:123456789012:voc-ops-alarms', 'OPS_ALERTS_ALARM_PREFIX': 'voc-alerts-123456789012-us-east-1'})
FAILED <scratch>/voc-datalake/lambda/shared/test/test_intake_age_alarm.py::test_no_alarm_without_the_inbox
============================== 1 failed in 2.21s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_intake_age_alarm.py::test_no_alarm_without_the_inbox
============================== 1 passed in 0.92s ===============================
```

```
============================== 1 passed in 1.22s ===============================
```

```
============================== 1 passed in 1.00s ===============================
```

## Reasons

- **tests_item**: the test pins one of the intake age alarm's rules, the one the break above breaks (the intake age alarm is made exactly when no intake queue is configured, so a deployment without the inbox gets it.).
- **real_path**: it drives the product's own code (ops_alerts.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert SLUG not in _alarms(TARGETS)
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
