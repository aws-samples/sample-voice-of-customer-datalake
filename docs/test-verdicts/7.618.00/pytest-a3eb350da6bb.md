---
item: 7.618.00
test: voc-datalake/lambda/shared/test/test_model_check.py::test_a_row_holding_only_a_claim_is_a_check_under_way_with_no_result
digest: 81cc61d44d30e04b90f1ba1814217e69a535ad3fe1df78cdfcb7ddf23e9b15a7
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e
sha: 0e0dec2a1a08758359667afb74b4ccca69b7b499
tree: 15c13dce748602ac6a6f483aafdfccd747c4875f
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_model_check.py::test_a_row_holding_only_a_claim_is_a_check_under_way_with_no_result
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (0e0dec2a1 with every 7.618.00 hand-over voc-lead had taken by 04:34 applied, unstaged: voc-mp-d's eight, voc-mp-g's resume-mark pin, frame wait, cursor v3, engineering reads fix and overflow fix, and voc-mp-e's S1) at 0e0dec2a1a08758359667afb74b4ccca69b7b499 (tree 15c13dce), the gate's own pinned command. The author's tree was not edited.

## Break

A row with no `quotas_read` reads it as false, not as unknown. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/model_check.py
+++ b/voc-datalake/lambda/shared/model_check.py
@@ -322,1 +322,1 @@
-                 quotas_read=item.get('quotas_read') if isinstance(item.get('quotas_read'), bool) else None)
+                 quotas_read=item.get('quotas_read') if isinstance(item.get('quotas_read'), bool) else False)
```

## Red

```
_____ test_a_row_holding_only_a_claim_is_a_check_under_way_with_no_result ______
<scratch>/voc-datalake/lambda/shared/test/test_model_check.py:375: in test_a_row_holding_only_a_claim_is_a_check_under_way_with_no_result
    assert check == model_check.Check(checked_at=None, release=None, models={}, under_way=True, claimed_at=NOW)
E   AssertionError: assert Check(checked...as_read=False) == Check(checked...tas_read=None)
E     
E     Omitting 7 identical items, use -vv to show
E     Differing attributes:
E     ['quotas_read']
E     
E     Drill down into differing attribute quotas_read:
E       quotas_read: False != None
FAILED <scratch>/voc-datalake/lambda/shared/test/test_model_check.py::test_a_row_holding_only_a_claim_is_a_check_under_way_with_no_result
============================== 1 failed in 1.61s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_model_check.py::test_a_row_holding_only_a_claim_is_a_check_under_way_with_no_result
============================== 1 passed in 1.61s ===============================
```

```
============================== 1 passed in 1.54s ===============================
```

```
============================== 1 passed in 1.55s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.618.00 (which models the deployment can call: the stored check, S1)'s rules, the one the break above breaks (a row with no `quotas_read` reads it as false, not as unknown).
- **real_path**: it drives the product's own code (model_check.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
