---
item: 7.623.00
test: voc-datalake/lambda/email_intake/test/test_model_calls_and_handler.py::test_the_relevance_gate_is_refused_only_when_the_check_fails_its_own_surfaces_walk
digest: c62f2a8a3fe81e5a5e4bdca2462b5144ea87ef872e46f352aede68ce92e33a99
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e
sha: 70aceb5cd9e9613eff1765b11ce6f6ffed48688f
tree: 69bf83bb54e30fe296468f5ef8c8620fbc6330ae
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/email_intake/test/test_model_calls_and_handler.py::test_the_relevance_gate_is_refused_only_when_the_check_fails_its_own_surfaces_walk
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (b737a8ada with voc-mp-e's S2a hand-over 12 and voc-lead's 07:12 lines applied, unstaged) at b737a8ada2cba6f5487fe5806c9c6a3db1b48354 (tree febaa49f), the gate's own pinned command. The author's tree was not edited.

## Break

The email relevance gate runs even when the model check refuses its surface's walk. In the scratch tree:

```diff
--- a/voc-datalake/lambda/email_intake/model_calls.py
+++ b/voc-datalake/lambda/email_intake/model_calls.py
@@ -86,2 +86,2 @@
-        count_model_check(MODEL_REFUSED_METRIC, SURFACE)
-        return False
+        count_model_check(MODEL_REFUSED_METRIC, SURFACE)
+        return True
```

## Red

```
_ test_the_relevance_gate_is_refused_only_when_the_check_fails_its_own_surfaces_walk _
<scratch>/voc-datalake/lambda/email_intake/test/test_model_calls_and_handler.py:196: in test_the_relevance_gate_is_refused_only_when_the_check_fails_its_own_surfaces_walk
    assert (refused, runs) == (False, True)
E   assert (True, True) == (False, True)
E     
E     At index 0 diff: True != False
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/email_intake/test/test_model_calls_and_handler.py::test_the_relevance_gate_is_refused_only_when_the_check_fails_its_own_surfaces_walk
============================== 1 failed in 0.48s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/email_intake/test/test_model_calls_and_handler.py::test_the_relevance_gate_is_refused_only_when_the_check_fails_its_own_surfaces_walk
============================== 1 passed in 0.44s ===============================
```

```
============================== 1 passed in 0.44s ===============================
```

```
============================== 1 passed in 0.43s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.623.00 (S2a: the pickers, the model resolution and every model call read the model check)'s rules, the one the break above breaks (the email relevance gate runs even when the model check refuses its surface's walk).
- **real_path**: it drives the product's own code (model_calls.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree 69bf83bb at 70aceb5cd9e9613eff1765b11ce6f6ffed48688f (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
