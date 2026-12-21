---
item: 7.618.00
test: voc-datalake/lambda/shared/test/test_model_check.py::test_a_failed_hand_overs_give_back_never_removes_a_newer_starts_claim
digest: 2daaa7d191806ef34cfd201da9d002b1d6455d4857c36eb12954266199aab66a
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e
sha: b737a8ada2cba6f5487fe5806c9c6a3db1b48354
tree: febaa49ff8b5a842676987f24417834e5cd11cc2
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item



## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_model_check.py::test_a_failed_hand_overs_give_back_never_removes_a_newer_starts_claim
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (0e0dec2a1 with every 7.618.00 hand-over voc-lead had taken by 04:34 applied, unstaged: voc-mp-d's eight, voc-mp-g's resume-mark pin, frame wait, cursor v3, engineering reads fix and overflow fix, and voc-mp-e's S1) at 0e0dec2a1a08758359667afb74b4ccca69b7b499 (tree 15c13dce), the gate's own pinned command. The author's tree was not edited.

## Break

A give-back removes whatever claim stands, a newer start's included. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/model_check.py
+++ b/voc-datalake/lambda/shared/model_check.py
@@ -418,3 +418,1 @@
-        table.update_item(Key=dict(ROW_KEY), UpdateExpression='REMOVE refresh_requested_at',
-                          ConditionExpression='refresh_requested_at = :mine',
-                          ExpressionAttributeValues={':mine': Decimal(claimed_at)})
+        table.update_item(Key=dict(ROW_KEY), UpdateExpression='REMOVE refresh_requested_at')
```

## Red

```
____ test_a_failed_hand_overs_give_back_never_removes_a_newer_starts_claim _____
<scratch>/voc-datalake/lambda/shared/test/test_model_check.py:660: in test_a_failed_hand_overs_give_back_never_removes_a_newer_starts_claim
    assert _row(table).get('refresh_requested_at') == newer
E   AssertionError: assert None == 1800000901
E    +  where None = <built-in method get of dict object at 0xf462d80de780>('refresh_requested_at')
E    +    where <built-in method get of dict object at 0xf462d80de780> = {'pk': 'SETTINGS#model_check', 'sk': 'current', 'models': {}}.get
E    +      where {'pk': 'SETTINGS#model_check', 'sk': 'current', 'models': {}} = _row(dynamodb.Table(name='aggregates'))
FAILED <scratch>/voc-datalake/lambda/shared/test/test_model_check.py::test_a_failed_hand_overs_give_back_never_removes_a_newer_starts_claim
============================== 1 failed in 1.57s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_model_check.py::test_a_failed_hand_overs_give_back_never_removes_a_newer_starts_claim
============================== 1 passed in 1.54s ===============================
```

```
============================== 1 passed in 1.56s ===============================
```

```
============================== 1 passed in 1.52s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.618.00 (which models the deployment can call: the stored check, S1)'s rules, the one the break above breaks (a give-back removes whatever claim stands, a newer start's included).
- **real_path**: it drives the product's own code (model_check.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree febaa49f at b737a8ada2cba6f5487fe5806c9c6a3db1b48354 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
