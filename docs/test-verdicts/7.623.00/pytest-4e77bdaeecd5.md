---
item: 7.623.00
test: voc-datalake/lambda/email_intake/test/test_intake.py::test_a_gate_the_model_check_refuses_spends_no_budget_and_keeps_the_reply
digest: a52f149f0ee71aa3550dd07520eab4e845c233b5085a92d56706845f05e9c81a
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

The pickers' API, the model resolution and every model call read 7.618.00's model check: the lists hold only the models the deployment can call, and the data path is never refused by the check, only…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/email_intake/test/test_intake.py::test_a_gate_the_model_check_refuses_spends_no_budget_and_keeps_the_reply
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (b737a8ada with voc-mp-e's S2a hand-over 12 and voc-lead's 07:12 lines applied, unstaged) at b737a8ada2cba6f5487fe5806c9c6a3db1b48354 (tree febaa49f), the gate's own pinned command. The author's tree was not edited.

## Break

An email whose relevance gate the model check refuses still spends budget before the reply is kept. In the scratch tree:

```diff
--- a/voc-datalake/lambda/email_intake/intake.py
+++ b/voc-datalake/lambda/email_intake/intake.py
@@ -232,4 +232,4 @@
-    if not model_calls.relevance_runs():  # (the model check refuses the gate: kept as feedback, no budget spent)
-        logger.warning('Relevance gate refused by the model check; keeping the reply')
-        return False
-    _spend(ctx)
+    _spend(ctx)
+    if not model_calls.relevance_runs():  # (the model check refuses the gate: kept as feedback, no budget spent)
+        logger.warning('Relevance gate refused by the model check; keeping the reply')
+        return False
```

## Red

```
___ test_a_gate_the_model_check_refuses_spends_no_budget_and_keeps_the_reply ___
<scratch>/voc-datalake/lambda/email_intake/test/test_intake.py:101: in test_a_gate_the_model_check_refuses_spends_no_budget_and_keeps_the_reply
    assert (outcome.status, _stats(aws).get('model_calls', 0)) == ('accepted', 0)
E   AssertionError: assert ('accepted', Decimal('1')) == ('accepted', 0)
E     
E     At index 1 diff: Decimal('1') != 0
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/email_intake/test/test_intake.py::test_a_gate_the_model_check_refuses_spends_no_budget_and_keeps_the_reply
============================== 1 failed in 1.06s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/email_intake/test/test_intake.py::test_a_gate_the_model_check_refuses_spends_no_budget_and_keeps_the_reply
============================== 1 passed in 0.89s ===============================
```

```
============================== 1 passed in 1.01s ===============================
```

```
============================== 1 passed in 1.00s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.623.00 (S2a: the pickers, the model resolution and every model call read the model check)'s rules, the one the break above breaks (an email whose relevance gate the model check refuses still spends budget before the reply is kept).
- **real_path**: it drives the product's own code (intake.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
