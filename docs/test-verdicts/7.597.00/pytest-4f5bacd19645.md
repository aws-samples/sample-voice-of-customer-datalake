---
item: 7.597.00
test: voc-datalake/lambda/shared/test/test_intake_age_alarm.py::test_the_threshold_clears_a_days_model_budget_deferral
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_intake_age_alarm.py::test_the_threshold_clears_a_days_model_budget_deferral
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 63 commit 2245904fa (tree d96f0bc4), the gate's own pinned command. The author's tree was not edited.

## Break

The threshold is lowered to exactly a day, under a day's deferral plus DEFER_UNTIL_MINUTE. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/ops_alerts.py
+++ b/voc-datalake/lambda/shared/ops_alerts.py
@@ -122,1 +122,1 @@
-INTAKE_AGE_THRESHOLD_SECONDS: Final = 36 * 3600
+INTAKE_AGE_THRESHOLD_SECONDS: Final = 24 * 3600  # voc-eval2 break
```

## Red

```
____________ test_the_threshold_clears_a_days_model_budget_deferral ____________
<scratch>/voc-datalake/lambda/shared/test/test_intake_age_alarm.py:41: in test_the_threshold_clears_a_days_model_budget_deferral
    assert ops_alerts.INTAKE_AGE_THRESHOLD_SECONDS > 24 * 3600 + handler.DEFER_UNTIL_MINUTE * 60
E   assert 86400 > ((24 * 3600) + (5 * 60))
E    +  where 86400 = ops_alerts.INTAKE_AGE_THRESHOLD_SECONDS
E    +  and   5 = handler.DEFER_UNTIL_MINUTE
FAILED <scratch>/voc-datalake/lambda/shared/test/test_intake_age_alarm.py::test_the_threshold_clears_a_days_model_budget_deferral
============================== 1 failed in 0.56s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_intake_age_alarm.py::test_the_threshold_clears_a_days_model_budget_deferral
============================== 1 passed in 0.53s ===============================
```

```
============================== 1 passed in 1.26s ===============================
```

```
============================== 1 passed in 1.39s ===============================
```

## Reasons

- **tests_item**: the test pins one of the intake age alarm's rules, the one the break above breaks (the threshold is lowered to exactly a day, under a day's deferral plus DEFER_UNTIL_MINUTE.).
- **real_path**: it drives the product's own code (ops_alerts.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert ops_alerts.INTAKE_AGE_THRESHOLD_SECONDS > 24 * 3600 + handler.DEFER_UNTIL_MINUTE * 60
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
